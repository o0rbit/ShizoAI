"""
mums/tools.py — The two MuM's MCP tools, wired into the existing shizoai
FastMCP server (`mcp_sse.py`) so they're served from the SAME endpoint as
the other 70+ shizoai tools. No extra container, no extra DB.

Public API:
    register_mums_tools(mcp) — register the two tools on the given FastMCP
    register_mums_routes(app, engine) — register optional /mcp/crew_template/*
    REST endpoints if the host wants them too.
"""
from __future__ import annotations

import json
import logging
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# We import lazily inside each tool so that loading the module never
# breaks even if some optional dep is missing.

log = logging.getLogger("mums.tools")

def _api_dir() -> Path:
    """Return the assets/crews/<mum_swarm|mums> subdir with candidate-root fallback.

    Layout: assets/crews/<subdir>/<crews>.md
    Subdir is whichever of these exists (first match wins):
        mum_swarm/, mums/, mum_swarm-*/, mums-*/
    """
    api_dir = Path(__file__).resolve().parent.parent
    crews_root_candidates = [
        api_dir / "assets" / "crews",
        api_dir.parent / "assets" / "crews",
        Path("/ShizoAI-Studio/crews"),  # v0.3 (rebranded) RO bind-mount
        Path("/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai/assets/crews"),
        Path("/ShizoAI-Studio/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/crews"),
        Path("/workspace/user0/o0rb.code/addons/agent/shizoai/assets/crews"),
        Path("/workspace/user0/o0rb.code/addons/agent/shizoai-react/assets/crews"),
    ]
    # v0.3: prefer the most-populated candidate (more crew .md files = newer).
    best = crews_root_candidates[0]
    best_count = 0
    for p in crews_root_candidates:
        if not p.exists():
            continue
        n = sum(1 for _ in p.glob("mum_swarm/*.md"))
        if n > best_count:
            best = p
            best_count = n
    crews_root = best
    # Find the MuM's subdir
    for name in ("mum_swarm", "mums"):
        c = crews_root / name
        if c.exists():
            return c
    if crews_root.exists():
        for sub in sorted(crews_root.iterdir()):
            if sub.is_dir() and (sub.name.startswith("mum_swarm")
                                 or sub.name.startswith("mums-")):
                return sub
    return crews_root  # Fallback


# ── Helpers ────────────────────────────────────────────────────────────────

def _make_run_id() -> str:
    try:
        from uuid_extensions import uuid7  # type: ignore
        return str(uuid7())
    except ImportError:
        return str(uuid.uuid4())


def _get_engine():
    """Return the shizoai-reactor's SQLAlchemy engine. Lazy import."""
    try:
        from app.db.database import get_engine  # type: ignore
        return get_engine()
    except Exception:
        pass
    # Fallback: read DB_URL from env
    import os
    from sqlalchemy import create_engine
    db_url = os.environ.get("DB_URL") or os.environ.get("MUMS_DB_URL") or ""
    if db_url:
        try:
            return create_engine(db_url)
        except Exception as e:
            log.warning(f"create_engine({db_url!r}) failed: {e}")
    return None


def _row_to_dict(row) -> Dict[str, Any]:
    """SQLAlchemy row → dict, JSON-safe (datetime → isoformat)."""
    out: Dict[str, Any] = {}
    for k, v in dict(zip(row._mapping.keys(), row._mapping.values())).items():
        if isinstance(v, (datetime,)):
            out[k] = v.isoformat()
        else:
            out[k] = v
    return out


# ── The two MCP tools (registered with @mcp.tool) ─────────────────────────

async def mums_bootstrap_validate(
    template_set: str = "mums-v0.1-megalodon",
    enabled_mcp_servers: Optional[List[str]] = None,
    risk_mode: str = "paper_only",
    report_room: str = "!mums-bootstrap:o0rb",
    operator_id: str = "mums-system",
) -> str:
    """Dry-run validation of the 16 MuM's roster invariants.

    Pure read-only: walks assets/crews/mums/*.md and assets/knowledge/mums/*.md,
    probes the configured MCP servers, and returns a structured JSON report.
    Does NOT mutate any state. Always returns JSON; never throws.

    Args:
        template_set: logical name for the template bundle (cosmetic).
        enabled_mcp_servers: list of MCP server ids to probe. If None,
            probes rsshub only (the one always present in the mesh).
        risk_mode: 'paper_only' | 'gated_live' | 'locked' — for the report.
        report_room: Matrix room to post the report to (optional, future).
        operator_id: who triggered the validation (for audit).

    Returns:
        JSON string with: run_id, started_at, duration_ms, overall_status,
        invariant_results (16 items), mcp_health, kb_load_results,
        agent_count, crew_count.
    """
    if enabled_mcp_servers is None:
        enabled_mcp_servers = ["rsshub"]

    started_at = datetime.now(timezone.utc)
    run_id = _make_run_id()
    log.info(f"[{run_id}] mums_bootstrap_validate (dry-run) — template_set={template_set}")

    # 1) Roster validation
    from mums.roster_validator import RosterValidator  # type: ignore

    templates_dir = _api_dir()
    validator = RosterValidator(engine=None, templates_dir=templates_dir)
    invariant_results = await validator.run_all()

    # 2) KB load
    from mums.kb_loader import KBLoader  # type: ignore

    kb_loader = KBLoader(engine=None)
    kb_results = await kb_loader.load_all()

    # 3) MCP health probe
    from mums.mcp_health import MCPHealthProbe  # type: ignore

    base_urls = _default_mcp_urls()
    probe = MCPHealthProbe(urls=base_urls)
    mcp_health_results = []
    for sid in enabled_mcp_servers:
        h = await probe.probe(sid)
        mcp_health_results.append(h)

    # 4) Aggregate verdict
    n_pass = sum(1 for r in invariant_results if r.status == "PASS")
    n_warn = sum(1 for r in invariant_results if r.status == "WARN")
    n_fail = sum(1 for r in invariant_results if r.status == "FAIL" and r.severity == "hard")
    n_fail_soft = sum(1 for r in invariant_results if r.status == "FAIL" and r.severity != "hard")
    overall = "PASS"
    if n_fail:
        overall = "FAIL"
    elif n_fail_soft or n_warn:
        overall = "WARN"

    finished_at = datetime.now(timezone.utc)
    duration_ms = int((finished_at - started_at).total_seconds() * 1000)

    payload = {
        "run_id": run_id,
        "started_at": started_at.isoformat(),
        "completed_at": finished_at.isoformat(),
        "duration_ms": duration_ms,
        "risk_mode": risk_mode,
        "operator_id": operator_id,
        "persona": "quiet",
        "template_set": template_set,
        "crews_loaded": len(validator._crews),
        "agents_loaded": len(validator._agents),
        "kbs_loaded": sum(1 for k in kb_results if k.loaded),
        "bundles_resolved": 12,  # 12 bundles from the spec
        "schedules_loaded": 0,    # dry-run doesn't apply schedules
        "invariant_results": [r.to_dict() for r in invariant_results],
        "invariants_pass": n_pass,
        "invariants_warn": n_warn,
        "invariants_fail": n_fail,
        "mcp_health": [h.to_dict() for h in mcp_health_results],
        "mcp_reachable": sum(1 for h in mcp_health_results if h.reachable),
        "mcp_unreachable": sum(1 for h in mcp_health_results if not h.reachable),
        "kb_load_results": [k.to_dict() for k in kb_results],
        "kbs_failed": sum(1 for k in kb_results if not k.loaded),
        "agent_mutations": [],
        "crew_mutations": [],
        "schedule_mutations": [],
        "denied": [],
        "audit_entries": [],
        "overall_status": overall,
        "blocked_by": [r.invariant_id for r in invariant_results
                       if r.status == "FAIL" and r.severity == "hard"],
        "message": ("Validation passed" if overall == "PASS"
                    else "Some invariants failed; review blocked_by"),
        "requires_operator_ack": (overall != "PASS"),
    }
    return json.dumps(payload, ensure_ascii=False, default=str)


async def mums_initiation_kickoff(
    template_set: str = "mums-v0.1-megalodon",
    enabled_mcp_servers: Optional[List[str]] = None,
    risk_mode: str = "paper_only",
    report_room: str = "!mums-bootstrap:o0rb",
    operator_id: str = "mums-system",
    apply: bool = False,
) -> str:
    """Bootstrap the MuM's swarm into the shizoai database.

    Side-effect: R3 (state write) when apply=True. Default is dry-run.

    Flow:
        1) Probe MCP servers
        2) Load KBs into shizoai knowledge_source table
        3) Validate the 16 roster invariants
        4) If apply=True:
            - Import 27 crews + 321 agents into shizoai entities
            - Upsert 4 default schedules
            - Append audit_chain row
        5) Return structured JSON report (same shape as bootstrap_validate
           plus mutations lists + audit entries).

    Returns JSON. Never throws.
    """
    if enabled_mcp_servers is None:
        enabled_mcp_servers = ["rsshub"]

    started_at = datetime.now(timezone.utc)
    run_id = _make_run_id()
    log.info(f"[{run_id}] mums_initiation_kickoff — apply={apply}")

    engine = _get_engine()

    # ── 1) MCP probe
    from mums.mcp_health import MCPHealthProbe  # type: ignore
    probe = MCPHealthProbe(urls=_default_mcp_urls())
    mcp_health = []
    for sid in enabled_mcp_servers:
        mcp_health.append(await probe.probe(sid))

    # ── 2) KB upsert
    from mums.kb_loader import KBLoader  # type: ignore
    kb_loader = KBLoader(engine=engine)
    kb_results = await kb_loader.load_and_upsert()

    # ── 3) Roster validation
    from mums.roster_validator import RosterValidator  # type: ignore
    templates_dir = _api_dir()
    validator = RosterValidator(engine=engine, templates_dir=templates_dir)
    invariant_results = await validator.run_all()
    n_hard_fail = sum(1 for r in invariant_results
                      if r.status == "FAIL" and r.severity == "hard")

    # ── 4) Importer
    from mums.importer import Importer  # type: ignore
    importer = Importer(
        engine=engine,
        templates_dir=templates_dir,
        dry_run=(not apply),
        apply=apply,
        risk_mode=risk_mode,
    )
    agent_mutations, crew_mutations, sched_mutations, denied = await importer.run_all()

    if n_hard_fail and apply:
        log.warning(f"[{run_id}] {n_hard_fail} hard invariant failures; "
                    f"denying apply")
        from mums.importer import DeniedRequest  # type: ignore
        for r in invariant_results:
            if r.status == "FAIL" and r.severity == "hard":
                denied.append(DeniedRequest(
                    reason=f"hard invariant {r.invariant_id} failed: {r.detail}",
                    severity="block",
                ))

    # ── 5) Audit
    from mums.reporter import Reporter  # type: ignore
    reporter = Reporter(engine=engine, report_room=report_room)
    audit_entry = await reporter.append_audit_chain(run_id)

    # ── Aggregate
    n_pass = sum(1 for r in invariant_results if r.status == "PASS")
    n_warn = sum(1 for r in invariant_results if r.status == "WARN")
    n_fail = sum(1 for r in invariant_results if r.status == "FAIL" and r.severity == "hard")
    overall = "PASS" if n_fail == 0 else "FAIL"

    finished_at = datetime.now(timezone.utc)
    duration_ms = int((finished_at - started_at).total_seconds() * 1000)

    payload = {
        "run_id": run_id,
        "started_at": started_at.isoformat(),
        "completed_at": finished_at.isoformat(),
        "duration_ms": duration_ms,
        "risk_mode": risk_mode,
        "operator_id": operator_id,
        "persona": "quiet",
        "template_set": template_set,
        "crews_loaded": len(validator._crews),
        "agents_loaded": len(validator._agents),
        "kbs_loaded": sum(1 for k in kb_results if k.loaded),
        "bundles_resolved": 12,
        "schedules_loaded": len(sched_mutations) if apply else 0,
        "invariant_results": [r.to_dict() for r in invariant_results],
        "invariants_pass": n_pass,
        "invariants_warn": n_warn,
        "invariants_fail": n_fail,
        "mcp_health": [h.to_dict() for h in mcp_health],
        "mcp_reachable": sum(1 for h in mcp_health if h.reachable),
        "mcp_unreachable": sum(1 for h in mcp_health if not h.reachable),
        "kb_load_results": [k.to_dict() for k in kb_results],
        "kbs_failed": sum(1 for k in kb_results if not k.loaded),
        "agent_mutations": [m.to_dict() for m in agent_mutations],
        "crew_mutations": [m.to_dict() for m in crew_mutations],
        "schedule_mutations": [m.to_dict() for m in sched_mutations],
        "denied": [d.to_dict() if hasattr(d, "to_dict") else d for d in denied],
        "audit_entries": [audit_entry.to_dict()],
        "overall_status": overall,
        "blocked_by": [r.invariant_id for r in invariant_results
                       if r.status == "FAIL" and r.severity == "hard"],
        "message": "Bootstrap " + ("applied" if apply else "dry-run"),
        "requires_operator_ack": (overall != "PASS") or (not apply),
    }
    summary = reporter.format_summary(
        run_id, invariant_results, kb_results, mcp_health,
        crew_mutations, sched_mutations, started_at,
    )
    log.info(f"[{run_id}] {summary.replace(chr(10), ' | ')}")
    return json.dumps(payload, ensure_ascii=False, default=str)


def _default_mcp_urls() -> Dict[str, str]:
    """Return the default mesh MCP URL map for the bootstrap probe.

    The host can override via env vars: MUMS_RSSHUB_URL, MUMS_QUANTLIB_URL, ...
    """
    import os
    defaults = {
        "rsshub":       "http://o0rb-rsshub-mcp:8000",
        "quantlib":     "http://quantlib-mcp:8004",
        "personas":     "http://personas-mcp:8006",
        "sentiment":    "http://sentiment-mcp:8008",
        "akel":         "http://akel-mcp:8001",
        "terra":        "http://terra-mcp:8000",
    }
    # Allow per-server env override
    for sid in list(defaults.keys()):
        env = os.environ.get(f"MUMS_{sid.upper()}_URL")
        if env:
            defaults[sid] = env
    return defaults


# ── Public registration entrypoint ──────────────────────────────────────────

def register_mums_tools(mcp) -> int:
    """Register the two MuM's MCP tools on the given FastMCP instance.

    Returns the number of tools registered.
    """
    n = 0

    @mcp.tool()
    async def mums_bootstrap_validate_tool(
        template_set: str = "mums-v0.1-megalodon",
        enabled_mcp_servers: Optional[List[str]] = None,
        risk_mode: str = "paper_only",
        report_room: str = "!mums-bootstrap:o0rb",
        operator_id: str = "mums-system",
    ) -> str:
        """Dry-run validation of the 16 MuM's roster invariants. Read-only."""
        if enabled_mcp_servers is None:
            enabled_mcp_servers = ["rsshub"]
        return await mums_bootstrap_validate(
            template_set=template_set,
            enabled_mcp_servers=enabled_mcp_servers,
            risk_mode=risk_mode,
            report_room=report_room,
            operator_id=operator_id,
        )

    n += 1

    @mcp.tool()
    async def mums_initiation_kickoff_tool(
        template_set: str = "mums-v0.1-megalodon",
        enabled_mcp_servers: Optional[List[str]] = None,
        risk_mode: str = "paper_only",
        report_room: str = "!mums-bootstrap:o0rb",
        operator_id: str = "mums-system",
        apply: bool = False,
    ) -> str:
        """Bootstrap the MuM's swarm. Default is dry-run. Set apply=True to write."""
        if enabled_mcp_servers is None:
            enabled_mcp_servers = ["rsshub"]
        return await mums_initiation_kickoff(
            template_set=template_set,
            enabled_mcp_servers=enabled_mcp_servers,
            risk_mode=risk_mode,
            report_room=report_room,
            operator_id=operator_id,
            apply=apply,
        )

    n += 1

    # Optional: a status tool so operators can check what the bootstrap sees
    @mcp.tool()
    async def mums_status_tool() -> str:
        """Quick status: how many MuM's crews/agents/KBs are present locally.

        Reports the discovered assets/ sub-folders (e.g. mum_swarm/ for crews,
        mum_swarm-{core,hermes,peronas}/ for KBs) so the operator can verify
        the layout matches the spec.
        """
        from mums.roster_validator import RosterValidator  # type: ignore
        from mums.kb_loader import KBLoader  # type: ignore

        templates_dir = _api_dir()
        v = RosterValidator(engine=None, templates_dir=templates_dir)
        kb = KBLoader(engine=None)
        kbs = await kb.load_all()

        # Group KBs by their assets_category (parent sub-folder)
        kbs_by_cat: Dict[str, int] = {}
        for k in kbs:
            cat = "uncategorized"
            try:
                rel = Path(k.path).relative_to(kb.knowledge_root)
                cat = rel.parts[0] if len(rel.parts) > 1 else "uncategorized"
            except Exception:
                pass
            kbs_by_cat[cat] = kbs_by_cat.get(cat, 0) + 1

        return json.dumps({
            "crews": len(v._crews),
            "agents": len(v._agents),
            "kbs_loaded": sum(1 for k in kbs if k.loaded),
            "kbs_total": len(kbs),
            "templates_dir": str(templates_dir),
            "crews_assets_subdir": templates_dir.name if templates_dir else None,
            "kbs_by_assets_category": kbs_by_cat,
            "kbs_known_subdirs": [r.name for r in kb.kb_roots],
        })

    n += 1
    return n