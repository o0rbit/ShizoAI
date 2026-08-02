#!/usr/bin/env python3
"""
MUMS_SMOKE_TEST.py — minimal end-to-end smoke test for the MuM's swarm.

Validates that the swarm artifacts are consistent and importable.
Designed to run in <5 minutes without requiring live MCP servers.

Test stages:
  1. Load all artifacts
  2. Validate 27/321/963 invariants
  3. Check KB↔Agent matrix
  4. Check Bundle→Tool resolution
  5. Check Roster plan ↔ Templates consistency
  6. Check Schedule YAML validity
  7. Check Risk YAML validity
  8. Check Operator Personas validity
  9. Check Helge v1 fixtures parse
 10. Simulate a minimal kickoff

Usage:
    python3 MUMS_SMOKE_TEST.py [--verbose]
    python3 MUMS_SMOKE_TEST.py --json > smoke_result.json

Exit code: 0 if all pass, 1 otherwise.
"""
import argparse
import json
import re
import sys
import time
import yaml
from collections import Counter
from pathlib import Path

ROOT = Path("/workspace/user0/o0rb.code")
DOCS = ROOT / "addons/agent/shizoai-react/assets/megalodon/docs"
KB_ROOT = ROOT / "addons/agent/shizoai-react/assets/knowledge/mums"
CREW_DIR = ROOT / "addons/agent/shizoai-react/assets/crews-new"
LEGACY_CREW_DIR = ROOT / "addons/agent/shizoai-react/assets/crews-new"

PASS, FAIL = "PASS", "FAIL"


class SmokeResult:
    def __init__(self, stage, name, status, detail="", duration_ms=0):
        self.stage = stage
        self.name = name
        self.status = status
        self.detail = detail
        self.duration_ms = duration_ms

    def to_dict(self):
        return {
            "stage": self.stage, "name": self.name, "status": self.status,
            "detail": self.detail, "duration_ms": self.duration_ms,
        }


def time_call(fn, *args, **kwargs):
    """Run fn and return (result, duration_ms)."""
    start = time.time()
    result = fn(*args, **kwargs)
    duration = int((time.time() - start) * 1000)
    # If result is a SmokeResult, set its duration_ms
    if isinstance(result, SmokeResult):
        result.duration_ms = duration
    return result, duration


def stage_1_load():
    """Stage 1: Load all artifacts."""
    artifacts = {}
    files = {
        "bundles": DOCS / "MUMS_CAPABILITY_BUNDLES.yaml",
        "matrix": DOCS / "MUMS_TOOL_OWNERSHIP_MATRIX.csv",
        "roster_plan": DOCS / "MUMS_AGENT_ROSTER_PLAN.md",
        "templates": DOCS / "MUMS_AGENT_BODY_TEMPLATES.md",
        "kb_assignment": DOCS / "MUMS_KB_AGENT_ASSIGNMENT_MATRIX.csv",
        "xcrew": DOCS / "MUMS_XCREW_ACTIVATIONS.yaml",
        "risk_limits": DOCS / "MUMS_RISK_LIMITS.yaml",
        "personas": DOCS / "MUMS_OPERATOR_PERSONAS.yaml",
        "schedules": DOCS / "MUMS_SCHEDULE_PRESETS.yaml",
        "bundle_tool_map": DOCS / "MUMS_BUNDLE_TOOL_MAP.yaml",
        "hermes_skill_sheets": DOCS / "MUMS_HERMES_SKILL_SHEETS.md",
        "init_spec": DOCS / "MUMS_INITIATION_KICKOFF_MCP_SPEC.md",
    }
    for key, path in files.items():
        if not path.exists():
            return SmokeResult("1", f"Load {key}", FAIL, f"missing: {path.name}"), None
    for key, path in files.items():
        if path.suffix in (".yaml", ".md"):
            artifacts[key] = path.read_text()
        else:
            artifacts[key] = path.read_text()
    return SmokeResult("1", "Load all artifacts", PASS, f"{len(files)} files loaded"), artifacts


def stage_2_invariants(artifacts):
    """Stage 2: Validate 27/321/963 invariants."""
    text = artifacts["templates"]
    agent_count = len(re.findall(r"^#### [MFC]-\d{2}-\d{2}", text, re.MULTILINE))
    crew_count = len(re.findall(r"^### [MFC]-\d{2}", text, re.MULTILINE))

    # Tier distribution
    tier_counts = Counter()
    for m in re.finditer(r"^#### ([MFC]-\d{2}-\d{2})", text, re.MULTILINE):
        short_id = m.group(1)
        tier_char = short_id[0]
        tier_counts[tier_char] += 1

    issues = []
    if agent_count != 321:
        issues.append(f"agents={agent_count} != 321")
    if crew_count != 27:
        issues.append(f"crews={crew_count} != 27")
    if tier_counts.get("F", 0) != 81:
        issues.append(f"T1={tier_counts.get('F', 0)} != 81")
    if tier_counts.get("C", 0) != 108:
        issues.append(f"T2={tier_counts.get('C', 0)} != 108")
    if tier_counts.get("M", 0) != 132:
        issues.append(f"T3={tier_counts.get('M', 0)} != 132")

    # Xcrew slots
    xcrew = yaml.safe_load(artifacts["xcrew"])
    total_slots = sum(len(a.get("xcrews", [])) for a in xcrew.get("activations", []))
    if total_slots > 963:
        issues.append(f"xcrew slots={total_slots} > 963")

    status = PASS if not issues else FAIL
    detail = "; ".join(issues) if issues else "27/321/963 all hold"
    return SmokeResult("2", "27/321/963 invariants", status, detail)


def stage_3_kb_matrix(artifacts):
    """Stage 3: Check KB↔Agent matrix integrity."""
    matrix_text = artifacts["kb_assignment"]
    # Count agent rows
    agent_rows = [l for l in matrix_text.split("\n")[1:]
                  if l.startswith("MUMS-A-")]
    # Count KB columns (from header)
    header = matrix_text.split("\n")[0]
    kb_cols = [c for c in header.split(",")[6:] if c.strip()]

    issues = []
    if len(agent_rows) != 321:
        issues.append(f"matrix agents={len(agent_rows)} != 321")
    if len(kb_cols) != 19:
        issues.append(f"KB columns={len(kb_cols)} != 19")

    status = PASS if not issues else FAIL
    return SmokeResult("3", "KB↔Agent matrix integrity", status,
                       "; ".join(issues) if issues else f"{len(agent_rows)} agents × {len(kb_cols)} KBs")


def stage_4_bundle_tool(artifacts):
    """Stage 4: Check Bundle→Tool resolution."""
    btm = yaml.safe_load(artifacts["bundle_tool_map"])
    bundles = btm.get("bundles", {})

    issues = []
    if len(bundles) != 12:
        issues.append(f"bundle count={len(bundles)} != 12")

    # Check R4 only on B07/B08
    r4_bundles = [bid for bid, b in bundles.items()
                  if "R4_execution_market" in b.get("side_effect_class", [])]
    expected_r4 = {"B07_execution_live", "B08_risk_veto"}
    if set(r4_bundles) != expected_r4:
        issues.append(f"R4 bundles={r4_bundles} != {expected_r4}")

    # Check R5 only on B11
    r5_bundles = [bid for bid, b in bundles.items()
                  if "R5_admin_shell_or_system" in b.get("side_effect_class", [])]
    if r5_bundles != ["B11_swarm_admin"]:
        issues.append(f"R5 bundles={r5_bundles} != ['B11_swarm_admin']")

    status = PASS if not issues else FAIL
    return SmokeResult("4", "Bundle→Tool resolution", status,
                       "; ".join(issues) if issues else f"{len(bundles)} bundles valid")


def stage_5_roster_templates(artifacts):
    """Stage 5: Check Roster plan ↔ Templates consistency.

    The plan is a high-level planning doc (mentions a few examples).
    The templates are the full implementation with all 321 agents.
    Check: every MUMS-A- ref in the plan exists in the templates.
    Do NOT require every template agent to be in the plan.
    """
    roster_plan = artifacts["roster_plan"]
    templates = artifacts["templates"]

    plan_agents = set(re.findall(r"MUMS-A-[FCM]-\d{2}-\d{2}", roster_plan))
    tmpl_agents = set(re.findall(r"MUMS-A-[FCM]-\d{2}-\d{2}", templates))

    # Only check forward direction: plan ⊆ templates
    in_plan_not_tmpl = plan_agents - tmpl_agents
    # Note: not checking the reverse (templates may have agents not in plan)

    issues = []
    if in_plan_not_tmpl:
        issues.append(f"{len(in_plan_not_tmpl)} agents in plan but not templates")
    if not plan_agents:
        issues.append("no agents referenced in plan (plan is empty?)")

    status = PASS if not issues else FAIL
    return SmokeResult("5", "Roster↔Templates consistency", status,
                       "; ".join(issues) if issues else f"plan ⊆ templates: {len(plan_agents)} refs")


def stage_6_schedules(artifacts):
    """Stage 6: Check Schedule YAML validity."""
    sched = yaml.safe_load(artifacts["schedules"])
    issues = []
    total = 0
    for group in ["core_schedules", "market_hours_schedules", "data_schedules", "incident_schedules"]:
        for sid, s in sched.get(group, {}).items():
            total += 1
            if not s.get("cron"):
                issues.append(f"{sid} missing cron")
            if not s.get("tz"):
                issues.append(f"{sid} missing tz")
            if s.get("tz") != "Europe/Berlin":
                issues.append(f"{sid} tz={s.get('tz')} (expected Europe/Berlin)")

    status = PASS if not issues else FAIL
    return SmokeResult("6", "Schedule YAML validity", status,
                       "; ".join(issues) if issues else f"{total} schedules valid")


def stage_7_risk(artifacts):
    """Stage 7: Check Risk YAML validity."""
    risk = yaml.safe_load(artifacts["risk_limits"])
    issues = []
    # Check core caps
    pl = risk.get("portfolio_limits", {})
    if pl.get("max_drawdown_pct", {}).get("hard_cap") != 18:
        issues.append("max_drawdown_pct.hard_cap != 18")
    if pl.get("total_capital_cap_usd", {}).get("hard_cap") != 1_000_000:
        issues.append("total_capital_cap_usd.hard_cap != 1M")

    # Check per-strategy
    psl = risk.get("per_strategy_limits", {})
    if not psl.get("strategies"):
        issues.append("no per-strategy limits defined")

    status = PASS if not issues else FAIL
    return SmokeResult("7", "Risk YAML validity", status,
                       "; ".join(issues) if issues else "all limits valid")


def stage_8_personas(artifacts):
    """Stage 8: Check Operator Personas validity."""
    personas = yaml.safe_load(artifacts["personas"])
    pdata = personas.get("personas", {})
    issues = []
    for pname in ["quiet", "active", "crisis"]:
        if pname not in pdata:
            issues.append(f"missing persona: {pname}")

    # Check transitions
    trans = personas.get("transitions", {})
    if not trans:
        issues.append("no persona transitions defined")

    status = PASS if not issues else FAIL
    return SmokeResult("8", "Operator Personas validity", status,
                       "; ".join(issues) if issues else f"{len(pdata)} personas, {len(trans)} transitions")


def stage_9_helge_fixtures():
    """Stage 9: Check Helge v1 fixtures parse."""
    if not LEGACY_CREW_DIR.exists():
        return SmokeResult("9", "Helge v1 fixtures", PASS, "no fixtures found (skipped)")
    count = 0
    for f in LEGACY_CREW_DIR.glob("*_crew.md"):
        try:
            text = f.read_text()
            if "# " in text and "##" in text:
                count += 1
        except Exception as e:
            return SmokeResult("9", "Helge v1 fixtures", FAIL, f"parse error in {f.name}: {e}")
    return SmokeResult("9", "Helge v1 fixtures", PASS, f"{count} fixture files parse")


def stage_10_simulate_kickoff(artifacts):
    """Stage 10: Simulate a minimal kickoff."""
    # Use the KBs and bundles to check that kickoff would succeed
    btm = yaml.safe_load(artifacts["bundle_tool_map"])
    bundles = btm.get("bundles", {})
    if len(bundles) != 12:
        return SmokeResult("10", "Simulate kickoff", FAIL, f"only {len(bundles)} bundles")

    # Check that for each agent, a default bundle can be assigned
    templates = artifacts["templates"]
    agent_count = len(re.findall(r"^#### [MFC]-\d{2}-\d{2}", templates, re.MULTILINE))
    if agent_count != 321:
        return SmokeResult("10", "Simulate kickoff", FAIL, f"only {agent_count} agents")

    # KBs
    kb_count = 0
    for root, _, files in __import__("os").walk(KB_ROOT):
        for f in files:
            if f.endswith(".md"):
                kb_count += 1
    if kb_count < 50:
        return SmokeResult("10", "Simulate kickoff", FAIL, f"only {kb_count} KBs")

    return SmokeResult("10", "Simulate kickoff (dry-run)", PASS,
                       f"would bootstrap 321 agents, 12 bundles, {kb_count} KBs")


def main():
    parser = argparse.ArgumentParser(description="MuM's smoke test")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    print("="*70)
    print("MuM's Smoke Test v0.1.0")
    print("="*70)

    results = []
    start_total = time.time()

    # Stage 1
    stage1_result = time_call(stage_1_load)
    # stage1_result is ((SmokeResult, artifacts), duration)
    r = stage1_result[0][0]
    artifacts = stage1_result[0][1]
    results.append(r)
    print(f"[Stage {r.stage}] {r.name}: {r.status} ({r.duration_ms}ms) — {r.detail}")
    if r.status == FAIL:
        print("\n[ABORT] Failed to load artifacts. Exiting.")
        sys.exit(1)

    # Stage 2-8
    for stage_fn in [stage_2_invariants, stage_3_kb_matrix, stage_4_bundle_tool,
                     stage_5_roster_templates, stage_6_schedules, stage_7_risk,
                     stage_8_personas]:
        r = time_call(stage_fn, artifacts)[0]
        results.append(r)
        sym = "✓" if r.status == PASS else "✗"
        print(f"[Stage {r.stage}] {sym} {r.name}: {r.status} ({r.duration_ms}ms) — {r.detail}")

    # Stage 9 (no artifacts arg)
    r = time_call(stage_9_helge_fixtures)[0]
    results.append(r)
    sym = "✓" if r.status == PASS else "✗"
    print(f"[Stage {r.stage}] {sym} {r.name}: {r.status} ({r.duration_ms}ms) — {r.detail}")

    # Stage 10
    r = time_call(stage_10_simulate_kickoff, artifacts)[0]
    results.append(r)
    sym = "✓" if r.status == PASS else "✗"
    print(f"[Stage {r.stage}] {sym} {r.name}: {r.status} ({r.duration_ms}ms) — {r.detail}")

    total_ms = int((time.time() - start_total) * 1000)
    n_pass = sum(1 for r in results if r.status == PASS)
    n_fail = sum(1 for r in results if r.status == FAIL)

    print()
    print("="*70)
    print(f"SUMMARY: {n_pass} PASS, {n_fail} FAIL (of {len(results)})")
    print(f"Total time: {total_ms}ms ({total_ms/1000:.1f}s)")
    print("="*70)

    if args.json:
        print(json.dumps({
            "results": [r.to_dict() for r in results],
            "summary": {"pass": n_pass, "fail": n_fail, "total": len(results),
                         "duration_ms": total_ms},
        }, indent=2))

    sys.exit(0 if n_fail == 0 else 1)


if __name__ == "__main__":
    main()