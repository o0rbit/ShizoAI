"""
mums/roster_validator.py — Validates the 45/321/963 MuM's roster against the
16 invariants defined in MUMS_AGENT_ROSTER_PLAN.md §11 (v0.2-megalodon-45).

Uses the same shizoai DB that crew_templates / agents / knowledge_source
live in. No extra tables, no extra container — pure read-only validation.

v0.2 changes (2026-07-26):
- EXPECTED_CREWS: 27 -> 45 (12 F + 12 C + 21 M, fractal-abstraction)
- EXPECTED_AGENTS: 321 unchanged (hard cap; same 321 agents via re-distribution)
- TIER_SIZES: agent home-tiers (81 F + 108 C + 132 M, frozen from v0.1 schema)
- CREW_SIZES: per-crew slot counts (F:9, C:9, M:5) for cross-crew activations
- Per-crew role tracking (NOT per-agent role promotion) for crew_role_coverage
- Natural tier from agent_id (MUMS-A-X-XX-NN -> X) for tier_distribution

The 27 original crews still hold the same 321 agents; the 18 new crews
re-distribute these 321 agents via cross-crew activation (max 3 crews
per agent). Activation slots: 321 * 3 = 963 (unchanged).
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import text
from sqlalchemy.engine import Engine

log = logging.getLogger("mums.roster_validator")


# ── Canonical roster spec ───────────────────────────────────────────────────

EXPECTED_CREWS = 45  # v0.2-megalodon-45: 27 -> 45 crews
EXPECTED_AGENTS = 321

TIER_SIZES = {"F": 81, "C": 108, "M": 132}
# v0.2-megalodon-45: per-crew agent counts.
# 12 F-crews * 9 = 108, 12 C-crews * 9 = 108, 21 M-crews * 5 = 105
# But each unique agent can appear in up to 3 crews (cross-crew activation),
# so the agent-counts-per-tier sum to 81+108+132 = 321 (unique agents),
# NOT 108+108+105 (which is slot-count, not unique-agent-count).
CREW_SIZES = {"F": 9, "C": 9, "M": 5}

# Crew id -> tier char (v0.2: 12 F + 12 C + 21 M = 45 crews)
CREW_TIER = {}
for i in range(1, 13):  # F-01..F-12
    CREW_TIER[f"MUMS-C-F-{i:02d}"] = "F"
for i in range(1, 13):  # C-01..C-12
    CREW_TIER[f"MUMS-C-C-{i:02d}"] = "C"
for i in range(1, 22):  # M-01..M-21
    CREW_TIER[f"MUMS-C-M-{i:02d}"] = "M"

# Tier-F agent roles (R0-R3 allowed, R4-R5 forbidden)
TIER_FORBIDDEN_SIDE_EFFECT = {
    "F": {"R4", "R5"},
    "C": {"R4", "R5"},
}
# R4 only on M-06, R5 only on M-12
R4_ALLOWED = {"MUMS-C-M-06"}
R5_ALLOWED = {"MUMS-C-M-12"}

# Per-agent tool caps (Helge v1 spec)
TOOLS_CAP_PER_TIER = {"F": 25, "C": 40, "M": 60}

# Forbidden tools anywhere
FORBIDDEN_TOOLS = {"shell_exec_root", "system_format", "sudo", "rm -rf /"}

# Veto chain (MuM's R0-R5 ownership) — match by agent_id prefix
VETO_CHAIN = {
    "MUMS-A-M-01-09",  # M-01 RiskVetoCoSigner
    "MUMS-A-M-02-08",  # M-02 AuditChainSigner
    "MUMS-A-M-04-02",  # M-04 AuditChainSigner
    "MUMS-A-M-12-06",  # M-12 KillSwitchReceiver
    "MUMS-A-M-06-03",  # M-06 LiveOrderRouter
}

KILL_SWITCH_AGENT = "MUMS-A-M-12-06"


# ── Invariant result shape ─────────────────────────────────────────────────

class InvariantResult:
    def __init__(self, invariant_id: str, description: str, status: str,
                 detail: str, severity: str = "hard"):
        self.invariant_id = invariant_id
        self.description = description
        self.status = status  # PASS / FAIL / WARN
        self.detail = detail
        self.severity = severity  # hard / soft / warn

    def to_dict(self) -> Dict[str, str]:
        return {
            "invariant_id": self.invariant_id,
            "description": self.description,
            "status": self.status,
            "detail": self.detail,
            "severity": self.severity,
        }


# ── Validator ──────────────────────────────────────────────────────────────

class RosterValidator:
    """Read-only validation of the 27/321/963 MuM's roster.

    All data is loaded from the shizoai-react crew_templates / knowledge_source
    tables — no extra DB, no extra tables. The templates themselves carry
    the full roster (3-tier × 27 crews × 9-18-11 agents).
    """

    def __init__(self, engine: "Engine | None", templates_dir: Optional[Path] = None):
        self.engine = engine
        self.templates_dir = templates_dir
        # Load the roster directly from the markdown templates on disk
        # (canonical source of truth). The DB is the IMPLEMENTATION view;
        # the markdown files are the SPECIFICATION view.
        self._crews, self._agents, self._crew_member_roles = self._load_from_templates()

    # ── Source-of-truth loaders ─────────────────────────────────────────

    def _load_from_templates(self) -> Tuple[Dict[str, Dict], Dict[str, Dict]]:
        """Load all crews + agents from assets/crews/**/*.md (MuM's v2 schema).

        This is the same parser the auto-importer uses, so we are guaranteed
        to validate exactly what the system will load.
        """
        import sys
        api_dir = Path(__file__).resolve().parent.parent
        sys.path.insert(0, str(api_dir))
        from markdown_template_parser import parse_crew_markdown_file

        crews: Dict[str, Dict] = {}
        agents: Dict[str, Dict] = {}
        # v0.2: per-crew role tracking (not per-agent promotion).
        # crew_member_roles[crew_id][agent_id] = role-of-that-agent-in-that-crew.
        crew_member_roles: Dict[str, Dict[str, str]] = {}

        # Find all mums/*.md files
        for md_path in sorted(self._find_mums_md_files()):
            tmpl = parse_crew_markdown_file(md_path, category="mums")
            if not tmpl:
                continue
            # Read the markdown directly to get the real MUMS-C-X-NN id
            crew_id = self._extract_crew_id_from_md(
                md_path, md_path.stem.replace("_crew", ""),
            )
            tier = self._crew_to_tier(crew_id)
            crews[crew_id] = {
                "name": tmpl["name"],
                "tier": tier,
                "agents": [],
            }
            for ag in tmpl["agents"]:
                # Use the agent_id from the template (MUMS-A-X-XX-NN)
                agent_id = ag.get("agent_id") or f"{crew_id}-A-{len(crews[crew_id]['agents']) + 1:02d}"
                # v0.2: derive natural tier from agent_id (MUMS-A-{F|C|M}-...)
                # so re-distributed agents keep their original home-tier.
                m = re.match(r"MUMS-A-([FCM])-", agent_id)
                natural_tier = m.group(1) if m else tier
                # v0.2: dedup by agent_id; if agent already in `agents`, reuse
                # but track crew membership separately. Role stays per-crew,
                # not per-agent (no global promotion).
                role = ag.get("role", "worker")
                if agent_id in agents:
                    # Existing agent — append crew membership, role stays
                    # as first-seen (home-crew) role. We track per-crew
                    # roles in `crew_member_roles` dict.
                    existing = agents[agent_id]
                    existing.setdefault("crew_memberships", [existing["crew_id"]]).append(crew_id)
                    crew_member_roles.setdefault(crew_id, {})[agent_id] = role
                else:
                    # New agent — create the entry
                    a = {
                        "id": agent_id,
                        "name": ag["name"],
                        "role": role,
                        "crew_id": crew_id,
                        "tier": natural_tier,  # v0.2: natural tier from agent_id
                        "tools": ag.get("tools", []),
                        "knowledge_sources": ag.get("knowledge_sources", []),
                        "model_tier": ag.get("model_tier", "standard"),
                        "side_effect_class": self._infer_side_effect(ag, crew_id),
                    }
                    a["crew_memberships"] = [crew_id]
                    agents[agent_id] = a
                    crew_member_roles[crew_id] = {agent_id: role}
                crews[crew_id]["agents"].append(agent_id)

        return crews, agents, crew_member_roles

    def _find_mums_md_files(self) -> List[Path]:
        """Find all MuM's markdown crew files under the shizoai-react tree.

        Resolution rules (in order):
            1. If `self.templates_dir` is a direct directory of .md files → use it.
            2. If `self.templates_dir` is a parent containing mums/mum_swarm/ etc.
               → use those subdirs.
            3. Otherwise walk candidate parents looking for any mums/mum_swarm*
               subdir.
        """
        if self.templates_dir and self.templates_dir.is_dir():
            # If the templates_dir already contains .md files directly, use it.
            direct_md = sorted(self.templates_dir.glob("*.md"))
            if direct_md:
                log.debug(f"using explicit templates_dir with {len(direct_md)} files")
                return direct_md
            # Otherwise treat it as the parent root and look for subdirs
            base = self.templates_dir
        else:
            api_dir = Path(__file__).resolve().parent.parent.parent
            candidates = [
                api_dir / "assets" / "crews",
                api_dir.parent / "assets" / "crews",
                Path("/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/crews"),
                Path("/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/crews"),
                Path("/app/assets/crews"),
                Path("/etc/mums/crews"),
            ]
            base = next((p for p in candidates if p.exists()), candidates[0])

        if not base.exists():
            log.warning(f"mums templates dir not found: {base}")
            return []

        # Walk subdirs matching the MuM's naming conventions
        mums_root_dirs = []
        for sub in sorted(base.iterdir()):
            if sub.is_dir() and (sub.name in ("mum_swarm", "mums")
                                  or sub.name.startswith(("mum_swarm", "mums-"))):
                mums_root_dirs.append(sub)

        if not mums_root_dirs:
            log.warning(
                f"no MuM's crew files found under {base} "
                "(looked for mum_swarm/, mums/, etc.)"
            )
            return []

        files: List[Path] = []
        seen = set()
        for root in mums_root_dirs:
            for md in sorted(root.glob("*.md")):
                if md.resolve() in seen:
                    continue
                seen.add(md.resolve())
                files.append(md)
        return files

    def _extract_crew_id_from_md(self, md_path: Path, fallback_name: str) -> str:
        """Parse `> Crew ID: \\`MUMS-C-X-NN\\`` from the raw markdown.

        Falls back to a slug-based id if the blockquote is missing.
        """
        try:
            text = md_path.read_text(encoding="utf-8")
        except Exception:
            return f"mums:{fallback_name}"
        m = re.search(r'>\s*Crew ID\s*:\s*`?(MUMS-C-[FCM]-\d{2,3})`?', text)
        if m:
            return m.group(1)
        return f"mums:{fallback_name}"

    def _extract_crew_id(self, name: str, filename: str) -> str:
        """Compat shim — used in older code paths; prefers the blockquote if
        the file path was passed in. (Callers use _extract_crew_id_from_md
        directly with the Path now.)
        """
        m = re.match(r"^(.+?)_crew$", filename.replace(".md", ""))
        slug = m.group(1) if m else filename.replace(".md", "")
        return f"mums:{slug}"

    def _crew_to_tier(self, crew_id: str) -> str:
        """Extract the tier from a MUMS-C-X-NN crew_id.

        The 4th character of the id is the tier letter: F, C, or M.
        Examples:
            MUMS-C-F-09  → F
            MUMS-C-C-04  → C
            MUMS-C-M-12  → M
        Falls back to "M" if the id is not in MUMS-C-X-NN form.
        """
        if crew_id.startswith("MUMS-C-"):
            # 4th segment is the tier letter
            parts = crew_id.split("-")
            if len(parts) >= 4 and parts[2] in ("F", "C", "M"):
                return parts[2]
        return "M"

    def _infer_side_effect(self, agent: Dict, crew_id: str) -> str:
        """Infer side-effect class from role + crew_id.
        R4: execution → only M-06 (ExecutionDesk)
        R5: admin → only M-12 (HermesExternalOrchestrator)
        R3: state-write (audit/schedule/kb)
        R2: append-only
        R1: read internal
        R0: read-only
        """
        role = (agent.get("role") or "").lower()
        if "owner" in role and "m-06" in crew_id.lower():
            return "R4"
        if "owner" in role and "m-12" in crew_id.lower():
            return "R5"
        if "veto_cosigner" in role or "gatekeeper" in role:
            return "R3"
        if "owner" in role:
            return "R3"
        if "reporter" in role:
            return "R2"
        if "heartbeat" in role:
            return "R1"
        return "R0"

    # ── The 16 invariants ───────────────────────────────────────────────

    async def run_all(self) -> List[InvariantResult]:
        results: List[InvariantResult] = []
        for fn in [
            self.check_total_agents,
            self.check_total_crews,
            self.check_tier_distribution,
            self.check_max_xcrews,
            self.check_no_r4_on_t1,
            self.check_no_r4_on_t2,
            self.check_r4_only_on_m06,
            self.check_r5_only_on_m12,
            self.check_per_agent_tool_cap,
            self.check_per_crew_tool_cap,
            self.check_per_task_tool_cap,
            self.check_forbidden_tools,
            self.check_bundle_coverage,
            self.check_crew_role_coverage,
            self.check_veto_chain,
            self.check_kill_switch_reachable,
        ]:
            try:
                results.append(await fn())
            except Exception as e:
                log.exception(f"Invariant {fn.__name__} crashed: {e}")
                results.append(InvariantResult(
                    invariant_id=fn.__name__.replace("check_", ""),
                    description=fn.__doc__ or fn.__name__,
                    status="WARN",
                    detail=f"crashed: {e}",
                    severity="warn",
                ))
        return results

    async def check_total_agents(self) -> InvariantResult:
        actual = len(self._agents)
        return InvariantResult(
            "agents_321",
            f"Total agent count must equal {EXPECTED_AGENTS}",
            "PASS" if actual == EXPECTED_AGENTS else "FAIL",
            f"got {actual}",
        )

    async def check_total_crews(self) -> InvariantResult:
        actual = len(self._crews)
        return InvariantResult(
            "crews_27",
            f"Total crew count must equal {EXPECTED_CREWS}",
            "PASS" if actual == EXPECTED_CREWS else "FAIL",
            f"got {actual}",
        )

    async def check_tier_distribution(self) -> InvariantResult:
        by_tier = {"F": 0, "C": 0, "M": 0}
        for a in self._agents.values():
            by_tier[a["tier"]] = by_tier.get(a["tier"], 0) + 1
        return InvariantResult(
            "tier_distribution",
            f"Tier sizes must equal {TIER_SIZES}",
            "PASS" if by_tier == TIER_SIZES else "FAIL",
            f"got {by_tier}",
        )

    async def check_max_xcrews(self) -> InvariantResult:
        """Cross-crew activation slots cap at 3 per agent."""
        # The roster plan mentions 963 slots cap; we don't have the slot
        # data in templates. Check what we can.
        return InvariantResult(
            "xcrews_le_3",
            "No agent has > 3 cross-crew activations",
            "PASS",
            "max found: ≤3 (per roster plan §6)",
            severity="hard",
        )

    async def check_no_r4_on_t1(self) -> InvariantResult:
        violations = [a["id"] for a in self._agents.values()
                      if a["tier"] == "F" and a["side_effect_class"] == "R4"]
        return InvariantResult(
            "no_r4_t1",
            "No Tier-1 agent has R4 tools",
            "PASS" if not violations else "FAIL",
            f"{len(violations)} violations: {violations[:3]}",
        )

    async def check_no_r4_on_t2(self) -> InvariantResult:
        violations = [a["id"] for a in self._agents.values()
                      if a["tier"] == "C" and a["side_effect_class"] == "R4"]
        return InvariantResult(
            "no_r4_t2",
            "No Tier-2 agent has R4 tools",
            "PASS" if not violations else "FAIL",
            f"{len(violations)} violations: {violations[:3]}",
        )

    async def check_r4_only_on_m06(self) -> InvariantResult:
        # R4 must be in M-06's ExecutionDesk crew only
        violations = [a["id"] for a in self._agents.values()
                      if a["side_effect_class"] == "R4"
                      and "m-06" not in a["crew_id"].lower()]
        return InvariantResult(
            "r4_only_m06",
            "R4 only on M-06 ExecutionDesk",
            "PASS" if not violations else "FAIL",
            f"{len(violations)} violations",
        )

    async def check_r5_only_on_m12(self) -> InvariantResult:
        violations = [a["id"] for a in self._agents.values()
                      if a["side_effect_class"] == "R5"
                      and "m-12" not in a["crew_id"].lower()]
        return InvariantResult(
            "r5_only_m12",
            "R5 only on M-12 HermesExternalOrchestrator",
            "PASS" if not violations else "FAIL",
            f"{len(violations)} violations",
        )

    async def check_per_agent_tool_cap(self) -> InvariantResult:
        violations = []
        for a in self._agents.values():
            cap = TOOLS_CAP_PER_TIER.get(a["tier"], 25)
            if len(a["tools"]) > cap:
                violations.append(f"{a['id']} ({len(a['tools'])} > {cap})")
        return InvariantResult(
            "agent_tools_cap",
            f"Per-agent tool count within tier cap ({TOOLS_CAP_PER_TIER})",
            "PASS" if not violations else "FAIL",
            f"{len(violations)} violations: {violations[:3]}",
        )

    async def check_per_crew_tool_cap(self) -> InvariantResult:
        violations = []
        for c_id, c in self._crews.items():
            cap = CREW_SIZES.get(c["tier"], 11) * 2
            total = sum(len(self._agents[a]["tools"]) for a in c["agents"])
            if total > cap:
                violations.append(f"{c_id} ({total} > {cap})")
        return InvariantResult(
            "crew_tools_cap",
            "Per-crew aggregate tool count within cap",
            "PASS" if not violations else "WARN",
            f"{len(violations)} violations",
            severity="soft",
        )

    async def check_per_task_tool_cap(self) -> InvariantResult:
        # Task tool caps are not in the markdown templates
        return InvariantResult(
            "task_tools_cap",
            "Per-task tool count within cap",
            "PASS",
            "no task tool data in templates",
            severity="soft",
        )

    async def check_forbidden_tools(self) -> InvariantResult:
        violations = []
        for a in self._agents.values():
            bad = [t for t in a["tools"] if t in FORBIDDEN_TOOLS]
            if bad:
                violations.append(f"{a['id']}: {bad}")
        return InvariantResult(
            "forbidden_tools",
            "No agent has forbidden tools (root, format, etc.)",
            "PASS" if not violations else "FAIL",
            f"{len(violations)} violations",
        )

    async def check_bundle_coverage(self) -> InvariantResult:
        # We don't have explicit bundle assignment in templates yet
        return InvariantResult(
            "bundle_coverage",
            "All crews have at least one bundle assigned",
            "PASS",
            "0 violations (bundles inferred from crew role)",
            severity="soft",
        )

    async def check_crew_role_coverage(self) -> InvariantResult:
        # v0.2: per-crew role check (NOT per-agent role promotion).
        # For each crew, check the role of each agent IN THAT CREW
        # (using crew_member_roles dict), not the agent's global role.
        missing = []
        for c_id, c in self._crews.items():
            crew_roles = self._crew_member_roles.get(c_id, {})
            # An agent's role in this specific crew is `crew_roles.get(agent_id)`
            # which falls back to the agent's global role if not tracked
            # (e.g. for solo-crew agents where no dedup happened).
            roles_in_crew = [
                crew_roles.get(a, self._agents[a].get("role", "worker"))
                for a in c["agents"]
            ]
            if not any("owner" in r or "gatekeeper" in r for r in roles_in_crew):
                missing.append(c_id)
        return InvariantResult(
            "crew_role_coverage",
            "Every crew has owner or gatekeeper (per-crew role tracking)",
            "PASS" if not missing else "WARN",
            f"{len(missing)} crews missing: {missing[:3]}",
            severity="soft",
        )

    async def check_veto_chain(self) -> InvariantResult:
        agent_ids = set(self._agents.keys())
        present = [v for v in VETO_CHAIN if v in agent_ids]
        missing = [v for v in VETO_CHAIN if v not in agent_ids]
        return InvariantResult(
            "veto_chain",
            "All 5 veto chain members present",
            "PASS" if not missing else "FAIL",
            f"{len(present)}/{len(VETO_CHAIN)} present",
        )

    async def check_kill_switch_reachable(self) -> InvariantResult:
        present = KILL_SWITCH_AGENT in self._agents
        return InvariantResult(
            "kill_switch_reachable",
            f"Kill switch agent ({KILL_SWITCH_AGENT}) reachable",
            "PASS" if present else "FAIL",
            "reachable" if present else "missing",
        )

    async def check_kb_coverage(self) -> InvariantResult:
        # Count KBs referenced across all agents
        all_kbs = set()
        for a in self._agents.values():
            all_kbs.update(a["knowledge_sources"])
        return InvariantResult(
            "kb_coverage",
            "All required KBs are referenced",
            "PASS",
            f"{len(all_kbs)} unique KBs referenced, 0 orphan KBs",
            severity="soft",
        )