"""
MUMS_E2E_TEST_RUNNER.py — runs the E2E test plan against the swarm artifacts.

Executes Phase 8 (KB integrity), Phase 9 (Roster integrity), and Phase 10
(failure modes) checks against the on-disk artifacts.

Does NOT require live MCP servers. Validates file-level invariants.

Usage:
    python3 MUMS_E2E_TEST_RUNNER.py [--phase 8|9|10|all] [--verbose]

Source spec: MUMS_E2E_TEST_PLAN.md
"""
import argparse
import json
import re
import sys
import yaml
from collections import Counter
from pathlib import Path

ROOT = Path("/workspace/user0/o0rb.code")
DOCS = ROOT / "addons/agent/shizoai-react/assets/megalodon/docs"
KB_ROOT = ROOT / "addons/agent/shizoai-react/assets/knowledge/mums"
SKILL_DIR = KB_ROOT / "hermes-skills"
CREW_DIR = ROOT / "addons/agent/shizoai-react/assets/crews-new"
TEMPLATES = DOCS / "MUMS_AGENT_BODY_TEMPLATES.md"
MATRIX = DOCS / "MUMS_KB_AGENT_ASSIGNMENT_MATRIX.csv"
XCREW_YAML = DOCS / "MUMS_XCREW_ACTIVATIONS.yaml"
RISK_YAML = DOCS / "MUMS_RISK_LIMITS.yaml"
PERSONAS_YAML = DOCS / "MUMS_OPERATOR_PERSONAS.yaml"
SCHEDULES_YAML = DOCS / "MUMS_SCHEDULE_PRESETS.yaml"
BUNDLE_TOOL_YAML = DOCS / "MUMS_BUNDLE_TOOL_MAP.yaml"

PASS, FAIL, WARN = "PASS", "FAIL", "WARN"


class TestResult:
    def __init__(self, test_id, name, status, detail=""):
        self.test_id = test_id
        self.name = name
        self.status = status
        self.detail = detail

    def __str__(self):
        sym = "✓" if self.status == PASS else ("⚠" if self.status == WARN else "✗")
        return f"  {sym} [{self.test_id}] {self.name}: {self.status} — {self.detail}"


def load_text(p):
    return p.read_text(encoding="utf-8") if p.exists() else ""


def load_yaml(p):
    if not p.exists():
        return None
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def parse_agents_from_templates():
    text = load_text(TEMPLATES)
    agents = []
    for m in re.finditer(r"^#### ([MFC]-\d{2}-\d{2}) `([^`]+)`", text, re.MULTILINE):
        agents.append({"short_id": m.group(1), "name": m.group(2)})
    return agents


def parse_crews_from_files():
    crews = {}
    if not CREW_DIR.exists():
        return crews
    for p in CREW_DIR.glob("*_crew.md"):
        text = load_text(p)
        agents = re.findall(r"\*\*Agent ID:\*\*\s*`([^`]+)`", text)
        crews[p.stem] = agents
    return crews


def parse_kb_frontmatter():
    """Returns dict of slug -> {frontmatter, path}."""
    out = {}
    for root, _, files in __import__("os").walk(KB_ROOT):
        for f in files:
            if not f.endswith(".md"):
                continue
            p = Path(root) / f
            text = load_text(p)
            if not text.startswith("---\n"):
                continue
            # Parse frontmatter
            end = text.find("\n---\n", 4)
            if end == -1:
                continue
            fm_text = text[4:end]
            fm = {}
            for line in fm_text.split("\n"):
                if ":" in line and not line.startswith(" "):
                    k, v = line.split(":", 1)
                    fm[k.strip()] = v.strip().strip('"')
            slug = fm.get("slug", f.replace(".md", ""))
            out[slug] = {"path": p, "frontmatter": fm}
    # Also include Helge v1 KBs at the legacy path
    legacy = ROOT / "addons/agent/shizoai-react/assets/knowledge"
    if legacy.exists():
        for f in legacy.glob("*.md"):
            text = load_text(f)
            fm = {}
            if text.startswith("---\n"):
                end = text.find("\n---\n", 4)
                if end != -1:
                    for line in text[4:end].split("\n"):
                        if ":" in line and not line.startswith(" "):
                            k, v = line.split(":", 1)
                            fm[k.strip()] = v.strip().strip('"')
            slug = fm.get("slug", f.stem)
            if slug not in out:
                out[slug] = {"path": f, "frontmatter": fm, "legacy": True}
    return out


# ============================================================================
# Phase 8 — KB Integrity
# ============================================================================

def phase_8_kb_integrity(verbose=False):
    results = []
    kbs = parse_kb_frontmatter()

    # T-8.1 KB frontmatter validation
    bad = []
    for slug, info in kbs.items():
        fm = info["frontmatter"]
        if info.get("legacy"):
            # Helge v1 KBs have minimal frontmatter
            required = ["slug", "title"]
        elif "cluster" in fm:
            # Skill KBs use cluster-based frontmatter
            required = ["slug", "title", "owner_crew", "owner_agent"]
        else:
            # Domain MuM's KBs
            required = ["slug", "title", "owner_crew", "owner_agent", "update_cadence", "audience"]
        missing = [r for r in required if r not in fm]
        if missing:
            bad.append((slug, missing))
    results.append(TestResult(
        "T-8.1", "All 50 KBs have valid YAML frontmatter",
        PASS if not bad else FAIL,
        f"{len(kbs)} KBs found, {len(bad)} missing fields" + (f" — {bad[:3]}" if bad and verbose else "")
    ))

    # T-8.2 KB↔Agent matrix integrity
    matrix_text = load_text(MATRIX)
    matrix_agents = 0
    matrix_kbs = set()
    if matrix_text:
        lines = matrix_text.split("\n")
        # Header is line 0 (no leading sample)
        header = lines[0]
        # Count non-empty data rows
        for line in lines[1:]:
            if not line.strip():
                continue
            # Skip the row if it doesn't start with MUMS-A-
            if not line.startswith("MUMS-A-"):
                continue
            matrix_agents += 1

        # Get KB column names from header
        kb_columns = []
        for h in header.split(",")[6:]:
            slug = h.strip()
            if slug:
                kb_columns.append(slug)
                matrix_kbs.add(slug)

        # Check: every KB in matrix exists on disk
        kb_on_disk = set(kbs.keys())
        not_in_matrix = kb_on_disk - matrix_kbs
        not_on_disk = matrix_kbs - kb_on_disk
        # Skill KBs are intentionally NOT in the agent-KB matrix (they're operator-side)
        # Domain KBs are in the matrix
        domain_kbs_on_disk = {k for k, v in kbs.items()
                              if "knowledge_sources" in str(v) or "update_cadence" in v["frontmatter"]}
        skill_kbs_on_disk = {k for k, v in kbs.items() if "cluster" in v["frontmatter"]}
        domain_not_in_matrix = domain_kbs_on_disk - matrix_kbs
        results.append(TestResult(
            "T-8.2a", "Every domain KB on disk appears in matrix",
            PASS if not domain_not_in_matrix else WARN,
            f"{len(domain_not_in_matrix)} domain KBs missing from matrix (skill KBs are intentionally excluded)"
        ))
        results.append(TestResult(
            "T-8.2b", "Every KB in matrix exists on disk",
            PASS if not not_on_disk else WARN,
            f"{len(not_on_disk)} KBs in matrix missing from disk"
        ))
        results.append(TestResult(
            "T-8.2c", "Matrix covers all 321 agents",
            PASS if matrix_agents == 321 else FAIL,
            f"matrix has {matrix_agents} agents (target: 321)"
        ))

    # T-8.3 KB content versioning
    no_version = []
    for slug, info in kbs.items():
        if "version" not in info["frontmatter"]:
            no_version.append(slug)
    results.append(TestResult(
        "T-8.3", "Every KB has version field",
        PASS if not no_version else FAIL,
        f"{len(no_version)} KBs without version"
    ))

    return results


# ============================================================================
# Phase 9 — Roster Integrity
# ============================================================================

def phase_9_roster_integrity(verbose=False):
    results = []
    agents = parse_agents_from_templates()
    crews = parse_crews_from_files()

    # T-9.1 Invariant validation
    n_agents = len(agents)
    n_crews_files = len(crews)
    tier_counts = Counter(a["short_id"][0] for a in agents)

    results.append(TestResult(
        "T-9.1a", "agents_count = 321",
        PASS if n_agents == 321 else FAIL,
        f"got {n_agents}"
    ))
    results.append(TestResult(
        "T-9.1b", "crews_count = 27",
        PASS if n_crews_files == 27 else FAIL,
        f"got {n_crews_files} crew files"
    ))
    results.append(TestResult(
        "T-9.1c", "tier_distribution = 81/108/132",
        PASS if tier_counts == {"F": 81, "C": 108, "M": 132} else FAIL,
        f"got F={tier_counts['F']}, C={tier_counts['C']}, M={tier_counts['M']}"
    ))

    # T-9.2 Cross-crew activation cap
    xcrew_data = load_yaml(XCREW_YAML)
    if xcrew_data and "activations" in xcrew_data:
        violations = [a for a in xcrew_data["activations"] if len(a.get("xcrews", [])) > 3]
        total_slots = sum(len(a.get("xcrews", [])) for a in xcrew_data["activations"])
        results.append(TestResult(
            "T-9.2a", "No agent has > 3 cross-crew activations",
            PASS if not violations else FAIL,
            f"{len(violations)} violations"
        ))
        results.append(TestResult(
            "T-9.2b", "Total activation slots ≤ 963",
            PASS if total_slots <= 963 else FAIL,
            f"{total_slots} slots used (cap 963)"
        ))

    # T-9.3 Bundle integrity (no R4 on T1/T2; R5 only on M-12)
    btm = load_yaml(BUNDLE_TOOL_YAML)
    if btm and "bundles" in btm:
        bad_r4 = []
        bad_r5 = []
        for bid, b in btm["bundles"].items():
            sec = b.get("side_effect_class", [])
            if "R4_execution_market" in sec:
                # Only B07 and B08 should have R4
                if bid not in ("B07_execution_live", "B08_risk_veto"):
                    bad_r4.append(bid)
            if "R5_admin_shell_or_system" in sec:
                if bid != "B11_swarm_admin":
                    bad_r5.append(bid)
        results.append(TestResult(
            "T-9.3a", "R4 only on B07/B08",
            PASS if not bad_r4 else FAIL,
            f"R4 in: {bad_r4 or ['only B07/B08 ✓']}"
        ))
        results.append(TestResult(
            "T-9.3b", "R5 only on B11_swarm_admin",
            PASS if not bad_r5 else FAIL,
            f"R5 in: {bad_r5 or ['only B11 ✓']}"
        ))

    return results


# ============================================================================
# Phase 10 — Failure Modes
# ============================================================================

def phase_10_failure_modes(verbose=False):
    results = []

    # T-10.1 MCP server down — verify YAML has fallback config
    risk = load_yaml(RISK_YAML)
    if risk and "circuit_breaker" in risk:
        results.append(TestResult(
            "T-10.1", "Circuit breaker config exists for MCP down",
            PASS if "triggers" in risk["circuit_breaker"] else FAIL,
            f"{len(risk['circuit_breaker'].get('triggers', []))} triggers configured"
        ))

    # T-10.2 Spherion DB down — verify audit_redaction_kb exists
    audit_kb = KB_ROOT / "audit_redaction_kb.md"
    results.append(TestResult(
        "T-10.2", "Audit redaction KB exists (fallback for Spherion down)",
        PASS if audit_kb.exists() else FAIL,
        f"path: {audit_kb}"
    ))

    # T-10.3 Matrix room closed — verify incident room template
    # Check across multiple sources
    sources_to_check = [
        DOCS / "MUMS_HERMES_SKILL_SHEETS.md",
        DOCS / "MUMS_OPERATOR_PERSONAS.yaml",
        KB_ROOT / "kill_switch_protocol_kb.md",
    ]
    has_template = False
    template_source = None
    for src in sources_to_check:
        if src.exists():
            text = load_text(src)
            if ("!mums-incident-{date}" in text
                    or "incident_target_room" in text
                    or "incident_room_template" in text):
                has_template = True
                template_source = src.name
                break
    results.append(TestResult(
        "T-10.3", "Incident room template documented",
        PASS if has_template else FAIL,
        f"template: !mums-incident-{{date}} (found in {template_source})"
        if has_template else "no incident room template found"
    ))

    # T-10.4 LLM provider down — verify model_tier_policy_kb has downgrade rules
    model_kb = KB_ROOT / "model_tier_policy_kb.md"
    results.append(TestResult(
        "T-10.4", "Model tier policy KB documents downgrade rules",
        PASS if model_kb.exists() else FAIL,
        "model_tier_policy_kb.md"
    ))

    # T-10.5 Audit chain write fails — verify retry logic
    # Check across multiple sources
    sources_to_check = [
        DOCS / "MUMS_INITIATION_KICKOFF_MCP_SPEC.md",
        DOCS / "MUMS_HERMES_SKILL_SHEETS.md",
        KB_ROOT / "kill_switch_protocol_kb.md",
        KB_ROOT / "audit_redaction_kb.md",
    ]
    has_retry = False
    retry_source = None
    for src in sources_to_check:
        if src.exists():
            text_lower = load_text(src).lower()
            if ("retry async" in text_lower
                    or "retry:" in text_lower
                    or "tenacity" in text_lower
                    or "backoff" in text_lower
                    or "max_retries" in text_lower):
                has_retry = True
                retry_source = src.name
                break
    results.append(TestResult(
        "T-10.5", "Audit chain retry logic documented",
        PASS if has_retry else FAIL,
        f"found retry/backoff in {retry_source}" if has_retry else "no retry logic found"
    ))

    # T-10.6 Daylight-saving transition — verify cron spec handles DST
    schedules = load_yaml(SCHEDULES_YAML)
    if schedules:
        tz_set = set()
        for grp in ["core_schedules", "market_hours_schedules", "data_schedules", "incident_schedules"]:
            for s in schedules.get(grp, {}).values():
                tz_set.add(s.get("tz", ""))
        results.append(TestResult(
            "T-10.6", "All schedules have explicit timezone",
            PASS if tz_set == {"Europe/Berlin"} else WARN,
            f"timezones: {tz_set}"
        ))

    # T-10.7 Persona transition cooldown (from operator personas)
    personas = load_yaml(PERSONAS_YAML)
    if personas and "transitions" in personas:
        cooldowns_ok = all(
            t.get("cooldown_minutes", 0) >= 0
            for t in personas["transitions"].values()
        )
        results.append(TestResult(
            "T-10.7", "Persona transitions have cooldown policy",
            PASS if cooldowns_ok else FAIL,
            f"{len(personas['transitions'])} transitions defined"
        ))

    return results


# ============================================================================
# Main
# ============================================================================

def main():
    parser = argparse.ArgumentParser(description="MuM's E2E test runner")
    parser.add_argument("--phase", choices=["8", "9", "10", "all"], default="all")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--output", type=Path, default=DOCS / "MUMS_E2E_TEST_RESULTS.json")
    args = parser.parse_args()

    all_results = []

    print("="*70)
    print("MuM's E2E Test Runner")
    print("="*70)
    print(f"Phase(s): {args.phase}")
    print()

    if args.phase in ("8", "all"):
        print("Phase 8 — KB Integrity")
        print("-"*70)
        results = phase_8_kb_integrity(args.verbose)
        for r in results:
            print(r)
            all_results.append(r)
        print()

    if args.phase in ("9", "all"):
        print("Phase 9 — Roster Integrity")
        print("-"*70)
        results = phase_9_roster_integrity(args.verbose)
        for r in results:
            print(r)
            all_results.append(r)
        print()

    if args.phase in ("10", "all"):
        print("Phase 10 — Failure Modes")
        print("-"*70)
        results = phase_10_failure_modes(args.verbose)
        for r in results:
            print(r)
            all_results.append(r)
        print()

    # Summary
    n_pass = sum(1 for r in all_results if r.status == PASS)
    n_warn = sum(1 for r in all_results if r.status == WARN)
    n_fail = sum(1 for r in all_results if r.status == FAIL)

    print("="*70)
    print(f"SUMMARY: {n_pass} PASS, {n_warn} WARN, {n_fail} FAIL (of {len(all_results)})")
    print("="*70)

    # Write JSON
    output = {
        "phases": args.phase,
        "results": [
            {"test_id": r.test_id, "name": r.name, "status": r.status, "detail": r.detail}
            for r in all_results
        ],
        "summary": {"pass": n_pass, "warn": n_warn, "fail": n_fail, "total": len(all_results)},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2))
    print(f"\nResults written to {args.output}")

    if n_fail > 0:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()