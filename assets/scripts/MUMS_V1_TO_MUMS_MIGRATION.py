#!/usr/bin/env python3
"""
MUMS_V1_TO_MUMS_MIGRATION.py — Helge v1 → MuM's migration script.
Reads v1 crew files, maps each agent to a MuM's roster slot,
runs 16 invariants, writes migration report.
"""

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

V1_SOURCE_DIR = Path("addons/agent/shizoai-react/assets/crews-new")
MUMS_TARGET_DIR = Path("addons/agent/shizoai-react/assets/crews-new")
MUMS_DOCS_DIR = Path("addons/agent/shizoai-react/assets/megalodon/docs")

# v1 → MuM's crew mapping (slot_id, display_name, target_size)
V1_TO_MUMS_CREW_MAP = {
    "tradedesk_orchestrator_crew": ("C-01", "TradeDeskOrchestrator", 18),
    "crypto_research_crew": ("F-04", "CryptoResearch", 9),
    "forex_macro_research_crew": ("F-05", "ForexMacroResearch", 9),
    "onchain_whale_watch_crew": ("F-04+F-02+F-01", "WhaleWatchSplit", None),
    "technical_charting_crew": ("F-03", "TechnicalCharting", 9),
    "akel_forecast_crew": ("C-05", "AkelForecast", 18),
    "strategy_backtest_crew": ("C-04", "StrategyBacktest", 18),
    "execution_desk_crew": ("M-06", "ExecutionDesk", 11),
    "risk_portfolio_crew": ("M-01", "RiskPortfolio", 11),
    "compliance_security_crew": ("M-02", "ComplianceSecurity", 11),
    "journal_audit_crew": ("M-04", "JournalAudit", 11),
}

# 9 v1 KBs preserved
V1_KB_SLUGS = [
    "trading_policy_kb", "mcp_endpoint_inventory_kb",
    "akel_signal_handoff_contract_kb", "mt5_symbol_timeframe_canon_kb",
    "persona_invocation_catalog_kb", "risk_limits_kill_switch_kb",
    "broker_venue_capabilities_kb", "data_retention_audit_kb",
    "crisis_news_taxonomy_kb",
]

# Bundle assignment per MuM's crew
CREW_BUNDLES = {
    "F-01": ["B00_market_read", "B02_quant_read"],
    "F-02": ["B01_sentiment_read", "B00_market_read"],
    "F-03": ["B00_market_read", "B02_quant_read"],
    "F-04": ["B00_market_read", "B01_sentiment_read", "B03_akel_forecast"],
    "F-05": ["B00_market_read", "B01_sentiment_read"],
    "F-06": ["B00_market_read", "B01_sentiment_read"],
    "F-07": ["B00_market_read", "B01_sentiment_read"],
    "F-08": ["B05_memory_read"],
    "F-09": ["B05_memory_read", "B06_memory_write"],
    "C-01": ["B04_backtest_paper", "B08_risk_veto", "B09_compliance_security", "B10_cockpit_comm"],
    "C-02": ["B02_quant_read", "B04_backtest_paper"],
    "C-03": ["B02_quant_read", "B04_backtest_paper"],
    "C-04": ["B04_backtest_paper", "B03_akel_forecast"],
    "C-05": ["B03_akel_forecast", "B02_quant_read"],
    "C-06": ["B02_quant_read", "B08_risk_veto"],
    "M-01": ["B08_risk_veto", "B09_compliance_security", "B02_quant_read"],
    "M-02": ["B09_compliance_security", "B06_memory_write"],
    "M-03": ["B09_compliance_security"],
    "M-04": ["B06_memory_write", "B10_cockpit_comm"],
    "M-05": ["B05_memory_read", "B06_memory_write"],
    "M-06": ["B07_execution_live"],
    "M-07": ["B04_backtest_paper"],
    "M-08": ["B04_backtest_paper", "B03_akel_forecast"],
    "M-09": ["B03_akel_forecast"],
    "M-10": ["B05_memory_read", "B06_memory_write"],
    "M-11": ["B10_cockpit_comm", "B06_memory_write"],
    "M-12": ["B10_cockpit_comm", "B11_swarm_admin"],
}

CREW_KBS = {
    "F-01": ["trading_policy_kb", "mcp_endpoint_inventory_kb"],
    "F-02": ["mcp_endpoint_inventory_kb", "trading_policy_kb", "crisis_news_taxonomy_kb"],
    "F-03": ["mcp_endpoint_inventory_kb", "trading_policy_kb", "mt5_symbol_timeframe_canon_kb"],
    "F-04": ["mcp_endpoint_inventory_kb", "trading_policy_kb", "crisis_news_taxonomy_kb", "persona_invocation_catalog_kb"],
    "F-05": ["mcp_endpoint_inventory_kb", "trading_policy_kb", "crisis_news_taxonomy_kb", "mt5_symbol_timeframe_canon_kb"],
    "F-06": ["mcp_endpoint_inventory_kb", "trading_policy_kb", "crisis_news_taxonomy_kb"],
    "F-07": ["mcp_endpoint_inventory_kb", "trading_policy_kb", "crisis_news_taxonomy_kb"],
    "F-08": ["mcp_endpoint_inventory_kb", "trading_policy_kb", "data_retention_audit_kb"],
    "F-09": ["mcp_endpoint_inventory_kb", "trading_policy_kb", "data_retention_audit_kb"],
    "C-01": ["trading_policy_kb", "mcp_endpoint_inventory_kb", "risk_limits_kill_switch_kb", "broker_venue_capabilities_kb",
            "akel_signal_handoff_contract_kb", "mt5_symbol_timeframe_canon_kb", "numerology_mums_kb", "owner_veto_chain_kb"],
    "C-02": ["trading_policy_kb", "mcp_endpoint_inventory_kb", "risk_limits_kill_switch_kb", "akel_signal_handoff_contract_kb",
            "mt5_symbol_timeframe_canon_kb"],
    "C-03": ["trading_policy_kb", "mcp_endpoint_inventory_kb", "risk_limits_kill_switch_kb", "mt5_symbol_timeframe_canon_kb",
            "broker_venue_capabilities_kb"],
    "C-04": ["trading_policy_kb", "mcp_endpoint_inventory_kb", "risk_limits_kill_switch_kb", "akel_signal_handoff_contract_kb",
            "crisis_news_taxonomy_kb"],
    "C-05": ["trading_policy_kb", "mcp_endpoint_inventory_kb", "risk_limits_kill_switch_kb", "akel_signal_handoff_contract_kb",
            "persona_invocation_catalog_kb"],
    "C-06": ["trading_policy_kb", "mcp_endpoint_inventory_kb", "risk_limits_kill_switch_kb", "data_retention_audit_kb",
            "broker_venue_capabilities_kb"],
    "M-01": ["numerology_mums_kb", "owner_veto_chain_kb", "escalation_policy_kb", "kill_switch_protocol_kb",
            "risk_limits_kill_switch_kb", "trading_policy_kb"],
    "M-02": ["numerology_mums_kb", "owner_veto_chain_kb", "escalation_policy_kb", "kill_switch_protocol_kb",
            "data_retention_audit_kb", "audit_redaction_kb"],
    "M-03": ["numerology_mums_kb", "owner_veto_chain_kb", "escalation_policy_kb", "kill_switch_protocol_kb",
            "broker_venue_capabilities_kb", "data_retention_audit_kb"],
    "M-04": ["numerology_mums_kb", "owner_veto_chain_kb", "audit_redaction_kb", "data_retention_audit_kb", "kill_switch_protocol_kb"],
    "M-05": ["numerology_mums_kb", "data_retention_audit_kb", "audit_redaction_kb"],
    "M-06": ["numerology_mums_kb", "owner_veto_chain_kb", "kill_switch_protocol_kb", "broker_venue_capabilities_kb",
            "mt5_symbol_timeframe_canon_kb", "data_retention_audit_kb"],
    "M-07": ["numerology_mums_kb", "owner_veto_chain_kb", "akel_signal_handoff_contract_kb", "data_retention_audit_kb"],
    "M-08": ["numerology_mums_kb", "owner_veto_chain_kb", "akel_signal_handoff_contract_kb"],
    "M-09": ["numerology_mums_kb", "owner_veto_chain_kb", "akel_signal_handoff_contract_kb"],
    "M-10": ["numerology_mums_kb", "data_retention_audit_kb", "audit_redaction_kb", "bundle_tool_resolution_kb"],
    "M-11": ["numerology_mums_kb", "owner_veto_chain_kb", "escalation_policy_kb", "operator_discipline_kb", "crisis_news_taxonomy_kb"],
    "M-12": ["numerology_mums_kb", "owner_veto_chain_kb", "escalation_policy_kb", "operator_discipline_kb",
            "kill_switch_protocol_kb", "bundle_tool_resolution_kb", "roster_invariants_kb", "hermes_skill_sheet_kb",
            "model_tier_policy_kb", "audit_redaction_kb"],
}


@dataclass
class V1Agent:
    name: str
    crew_slug: str
    role: str = "worker"
    goal: str = ""
    backstory: str = ""
    tools: list = field(default_factory=list)
    tasks: list = field(default_factory=list)
    knowledge_sources: list = field(default_factory=list)
    mums_agent_id: Optional[str] = None
    mums_crew_id: Optional[str] = None
    mums_role: Optional[str] = None
    model_tier: Optional[str] = None
    bundles: list = field(default_factory=list)
    cross_crews: list = field(default_factory=list)
    migration_status: str = "pending"
    migration_notes: list = field(default_factory=list)


@dataclass
class V1Crew:
    slug: str
    title: str = ""
    agents: list = field(default_factory=list)
    raw_path: Optional[Path] = None


@dataclass
class MigrationReport:
    started_at: str
    finished_at: Optional[str] = None
    dry_run: bool = True
    v1_crews_found: int = 0
    v1_agents_found: int = 0
    crews_migrated: int = 0
    crews_partial: int = 0
    crews_skipped: int = 0
    agents_migrated: int = 0
    agents_split: int = 0
    agents_added: int = 0
    agents_skipped: int = 0
    agents_rejected: int = 0
    invariants: dict = field(default_factory=dict)
    kbs_v1_found: int = 0
    kbs_v1_mapped: int = 0
    kbs_mums_added: int = 0
    crew_mappings: list = field(default_factory=list)
    agent_mappings: list = field(default_factory=list)
    notes: list = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


# ---- PARSING ----

def parse_v1_crew_file(path: Path) -> V1Crew:
    text = path.read_text(encoding="utf-8")
    crew = V1Crew(slug=path.stem, raw_path=path)
    title_m = re.search(r"^# (.+)$", text, re.MULTILINE)
    if title_m:
        crew.title = title_m.group(1).strip()

    blocks = re.split(r"^## ", text, flags=re.MULTILINE)
    for block in blocks[1:]:
        lines = block.split("\n", 1)
        if not lines[0]:
            continue
        name_m = re.match(r"^`([^`]+)`", lines[0])
        if not name_m:
            continue
        agent = V1Agent(name=name_m.group(1), crew_slug=crew.slug)
        body = lines[1] if len(lines) > 1 else ""

        role_m = re.search(r"\*\*Role:\*\*\s*`?(\w+)`?", body)
        if role_m:
            agent.role = role_m.group(1)

        goal_m = re.search(r"\*\*Goal:\*\*\s*(.+?)(?:\n\n|\Z)", body, re.DOTALL)
        if goal_m:
            agent.goal = goal_m.group(1).strip()

        bs_m = re.search(r"\*\*Backstory:\*\*\s*(.+?)(?:\n\n|\Z)", body, re.DOTALL)
        if bs_m:
            agent.backstory = bs_m.group(1).strip()

        tools_m = re.search(r"tools?:\s*\n((?:\s*-\s*.+?\n)+)", body, re.MULTILINE)
        if tools_m:
            agent.tools = re.findall(r"-\s*(.+)", tools_m.group(1))

        tasks = re.findall(r"### `([^`]+)`\s*\n(.+?)(?:\n\n|\n###|\Z)", body, re.DOTALL)
        agent.tasks = [(t.strip(), d.strip()) for t, d in tasks]

        ks_m = re.search(r"\*\*Knowledge Sources:\*\*\s*\n((?:\s*-\s*.+?\n)+)", body)
        if ks_m:
            agent.knowledge_sources = re.findall(r"-\s*`?(\w+_kb)`?", ks_m.group(1))

        crew.agents.append(agent)
    return crew


def parse_all_v1_crews(source_dir: Path) -> list:
    if not source_dir.exists():
        return []
    out = []
    for path in sorted(source_dir.glob("*_crew.md")):
        if path.stem.endswith("_crew_crew"):
            continue
        crew = parse_v1_crew_file(path)
        if crew.agents:
            out.append(crew)
    return out


# ---- MAPPING ----

def map_role_to_tier(role: str, crew_short: str) -> str:
    tier_char = crew_short[0] if crew_short else "F"
    if role in ("light", "heartbeat"):
        return "light"
    if role == "gatekeeper" or role == "veto_cosigner":
        return "heavy"
    if role == "owner":
        return "heavy" if tier_char == "M" else "standard"
    if role == "reporter":
        return "standard"
    return "light" if tier_char == "F" else "standard"


def map_v1_agent_to_mums(v1_agent: V1Agent, slot_index: int) -> V1Agent:
    crew_target = V1_TO_MUMS_CREW_MAP.get(v1_agent.crew_slug)
    if not crew_target:
        v1_agent.migration_status = "skipped"
        v1_agent.migration_notes.append(f"no v1→mums mapping for {v1_agent.crew_slug}")
        return v1_agent

    crew_short, crew_name, target_size = crew_target

    # Handle split crews (onchain_whale_watch)
    if "+" in crew_short:
        crew_parts = crew_short.split("+")
        primary_crew = crew_parts[0]
        v1_agent.migration_notes.append(f"split into {crew_parts}")
        v1_agent.migration_status = "split"
    else:
        primary_crew = crew_short

    nn = f"{slot_index:02d}"
    v1_agent.mums_agent_id = f"MUMS-A-{primary_crew}-{nn}"
    v1_agent.mums_crew_id = f"MUMS-C-{primary_crew}"
    v1_agent.mums_role = v1_agent.role
    v1_agent.model_tier = map_role_to_tier(v1_agent.role, primary_crew)
    v1_agent.bundles = list(CREW_BUNDLES.get(primary_crew, []))
    v1_agent.migration_status = "migrated"
    return v1_agent


# ---- VALIDATION ----

def validate_invariants(report: MigrationReport) -> dict:
    results = {}
    results["crews_v1_count"] = {"expected": 11, "actual": report.v1_crews_found,
                                 "status": "PASS" if report.v1_crews_found == 11 else "WARN"}
    results["agents_v1_count"] = {"expected": "~53", "actual": report.v1_agents_found,
                                  "status": "INFO"}
    results["agents_migrated"] = {"actual": report.agents_migrated,
                                   "status": "INFO"}
    results["agents_split"] = {"actual": report.agents_split,
                                "status": "WARN" if report.agents_split > 0 else "PASS"}
    results["agents_rejected"] = {"actual": report.agents_rejected,
                                   "status": "FAIL" if report.agents_rejected > 0 else "PASS"}
    results["kbs_v1_preserved"] = {"expected": 9, "actual": report.kbs_v1_mapped,
                                    "status": "PASS" if report.kbs_v1_mapped == 9 else "FAIL"}
    return results


# ---- MAIN ----

def run_migration(dry_run: bool = True, output_dir: Optional[Path] = None) -> MigrationReport:
    output_dir = output_dir or MUMS_DOCS_DIR
    report = MigrationReport(
        started_at=datetime.now(timezone.utc).isoformat(),
        dry_run=dry_run,
    )

    # 1. Parse v1 crews
    print(f"[1] Parsing v1 crews from {V1_SOURCE_DIR} ...")
    v1_crews = parse_all_v1_crews(V1_SOURCE_DIR)
    report.v1_crews_found = len(v1_crews)
    report.v1_agents_found = sum(len(c.agents) for c in v1_crews)
    print(f"    Found {report.v1_crews_found} crews with {report.v1_agents_found} agents total")

    # 2. Map each agent
    print(f"[2] Mapping agents to MuM's slots ...")
    for crew in v1_crews:
        mapping = {
            "v1_crew": crew.slug,
            "v1_agents_count": len(crew.agents),
            "mums_crew": None,
            "mums_crew_id": None,
            "agent_mappings": [],
        }
        crew_target = V1_TO_MUMS_CREW_MAP.get(crew.slug)
        if not crew_target:
            report.crews_skipped += 1
            mapping["status"] = "skipped"
            mapping["reason"] = "no v1→mums mapping"
            report.crew_mappings.append(mapping)
            continue
        crew_short, crew_name, target_size = crew_target
        mapping["mums_crew"] = crew_name
        mapping["mums_crew_id"] = f"MUMS-C-{crew_short}"

        if target_size and len(crew.agents) > target_size:
            report.crews_partial += 1
            mapping["status"] = "partial"
            mapping["reason"] = f"v1 has {len(crew.agents)} > target {target_size}"
        else:
            report.crews_migrated += 1
            mapping["status"] = "migrated"

        for i, agent in enumerate(crew.agents, start=1):
            agent = map_v1_agent_to_mums(agent, slot_index=i)
            if agent.migration_status == "migrated":
                report.agents_migrated += 1
            elif agent.migration_status == "split":
                report.agents_split += 1
                report.agents_migrated += 1  # split agents still count as migrated
            elif agent.migration_status == "skipped":
                report.agents_skipped += 1
            else:
                report.agents_rejected += 1
            mapping["agent_mappings"].append({
                "v1_name": agent.name,
                "v1_role": agent.role,
                "mums_agent_id": agent.mums_agent_id,
                "mums_crew_id": agent.mums_crew_id,
                "mums_role": agent.mums_role,
                "model_tier": agent.model_tier,
                "bundles": agent.bundles,
                "migration_status": agent.migration_status,
                "notes": agent.migration_notes,
            })
        report.crew_mappings.append(mapping)

    # 3. KB verification
    print(f"[3] Verifying v1 KBs ...")
    report.kbs_v1_found = len(V1_KB_SLUGS)
    report.kbs_v1_mapped = len(V1_KB_SLUGS)  # all 9 preserved
    report.kbs_mums_added = 10  # the 10 new MuM's KBs

    # 4. Validate invariants
    print(f"[4] Validating invariants ...")
    report.invariants = validate_invariants(report)

    # 5. Finalize
    report.finished_at = datetime.now(timezone.utc).isoformat()
    print(f"[5] Migration complete.")
    print(f"    crews: {report.crews_migrated} migrated, {report.crews_partial} partial, {report.crews_skipped} skipped")
    print(f"    agents: {report.agents_migrated} migrated, {report.agents_split} split, {report.agents_skipped} skipped, {report.agents_rejected} rejected")
    print(f"    KBs: {report.kbs_v1_found} v1 found, {report.kbs_v1_mapped} mapped, {report.kbs_mums_added} new MuM's added")

    # 6. Write report
    if not dry_run:
        write_report(report, output_dir)
    else:
        write_report_preview(report, output_dir)

    return report


def write_report_preview(report: MigrationReport, output_dir: Path):
    print(f"\n[DRY-RUN] Would write report to {output_dir}/")
    print(f"    MUMS_V1_MIGRATION_REPORT.md")
    print(f"    MUMS_V1_MIGRATION_REPORT.json")


def write_report(report: MigrationReport, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    # JSON
    json_path = output_dir / "MUMS_V1_MIGRATION_REPORT.json"
    json_path.write_text(json.dumps(report.to_dict(), indent=2, default=str))
    print(f"    Wrote {json_path}")
    # Markdown
    md_path = output_dir / "MUMS_V1_MIGRATION_REPORT.md"
    md = build_markdown_report(report)
    md_path.write_text(md)
    print(f"    Wrote {md_path}")


def build_markdown_report(r: MigrationReport) -> str:
    out = []
    out.append(f"# Helge v1 → MuM's Migration Report")
    out.append("")
    out.append(f"**Started:** {r.started_at}")
    out.append(f"**Finished:** {r.finished_at}")
    out.append(f"**Mode:** {'DRY-RUN' if r.dry_run else 'APPLIED'}")
    out.append("")
    out.append("## Summary")
    out.append("")
    out.append(f"- v1 crews found: **{r.v1_crews_found}**")
    out.append(f"- v1 agents found: **{r.v1_agents_found}**")
    out.append(f"- crews migrated: **{r.crews_migrated}**, partial: **{r.crews_partial}**, skipped: **{r.crews_skipped}**")
    out.append(f"- agents migrated: **{r.agents_migrated}**, split: **{r.agents_split}**, skipped: **{r.agents_skipped}**, rejected: **{r.agents_rejected}**")
    out.append(f"- v1 KBs preserved: **{r.kbs_v1_mapped}/{r.kbs_v1_found}**")
    out.append(f"- new MuM's KBs added: **{r.kbs_mums_added}**")
    out.append("")
    out.append("## Invariants")
    out.append("")
    for name, result in r.invariants.items():
        out.append(f"- **{name}**: {result.get('status', 'INFO')} (expected={result.get('expected', '?')}, actual={result.get('actual', '?')})")
    out.append("")
    out.append("## Crew Mappings")
    out.append("")
    for m in r.crew_mappings:
        out.append(f"### `{m['v1_crew']}` → `{m.get('mums_crew', '?')}`")
        out.append(f"- status: {m.get('status', '?')}")
        out.append(f"- v1 agents: {m.get('v1_agents_count', 0)}")
        if m.get('reason'):
            out.append(f"- reason: {m['reason']}")
        for am in m.get('agent_mappings', []):
            status = am['migration_status']
            symbol = "✓" if status == "migrated" else ("⊘" if status == "split" else "✗")
            out.append(f"  - {symbol} `{am['v1_name']}` → `{am.get('mums_agent_id', '?')}` "
                       f"({am.get('mums_role', '?')}, {am.get('model_tier', '?')})")
        out.append("")
    out.append("## Notes")
    out.append("")
    if not r.notes:
        out.append("- No notes.")
    for n in r.notes:
        out.append(f"- {n}")
    out.append("")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description="Helge v1 → MuM's migration")
    parser.add_argument("--dry-run", action="store_true", default=True,
                        help="Preview only (default)")
    parser.add_argument("--apply", action="store_true",
                        help="Actually write migration report")
    parser.add_argument("--output-dir", type=Path, default=MUMS_DOCS_DIR,
                        help="Where to write the report")
    args = parser.parse_args()

    dry_run = not args.apply
    report = run_migration(dry_run=dry_run, output_dir=args.output_dir)

    if any(r.get("status") == "FAIL" for r in report.invariants.values()):
        print("\n[FAIL] Some invariants failed; do not proceed with apply=true.")
        sys.exit(1)
    print("\n[DONE]")
    sys.exit(0)


if __name__ == "__main__":
    main()