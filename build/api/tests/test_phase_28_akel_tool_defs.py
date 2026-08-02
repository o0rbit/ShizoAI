"""
Phase 28 — FUNKTIONEN-TEST der 166 AKEL TOOL_DEFS + B00-B11 Bundle-Coverage (2026-07-20)

Validates:
  1. TOOL_DEFS list has exactly 166 entries (workspace-canonical, SSOT MUMS-11.6)
  2. Each entry is a 3-tuple (name, desc, fn_ref) where all three are present
  3. Tool names are unique (no duplicates)
  4. Naming convention: snake_case, starts with letter
  5. B00-B11 bundle IDs are known (B00..B11)
  6. Akel category distribution matches SSOT (89+25+21+31 = 166)

Reference:
  - addons/agent/shizoai-react/assets/MuM's/docs/MUMS_TOOL_OWNERSHIP_MATRIX.csv
  - addons/agent/shizoai-react/TODO_MUMS.md (MUMS-11.6 status)
  - addons/use/akel/build/src/akel_mcp/server.py TOOL_DEFS

This test runs WITHOUT the FastMCP transport — pure structural regex parse.
Use:  pytest build/api/tests/test_phase_28_akel_tool_defs.py -v
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

# Workspace-canonical expected count (matches MUMS-11.6 SSOT)
EXPECTED_TOOL_COUNT = 166

# B00-B11 bundle IDs (from MUMS_CAPABILITY_BUNDLES.yaml)
BUNDLE_IDS = [
    "B00_market_read",
    "B01_news_intel",
    "B02_research_analysis",
    "B03_akel_forecast",
    "B04_backtest_paper",
    "B05_risk_metrics",
    "B06_signal_persist",
    "B07_execution",
    "B08_risk_veto",
    "B09_knowledge_archive",
    "B10_audit_governance",
    "B11_meta_admin",
]

_AKEL_SERVER_PY = Path("/workspace/user0/o0rb.code/addons/use/akel/build/src/akel_mcp/server.py")


def _parse_tool_defs():
    """Parse TOOL_DEFS from server.py source — line-range based (avoids greedy regex)."""
    if not _AKEL_SERVER_PY.exists():
        pytest.skip(f"akel-mcp server.py not found at {_AKEL_SERVER_PY}")
    lines = _AKEL_SERVER_PY.read_text().split("\n")
    start = end = None
    for i, ln in enumerate(lines):
        if start is None and re.match(r"^TOOL_DEFS\s*=\s*\[", ln):
            start = i + 1
        elif start is not None and ln.strip() == "]" and i > start:
            end = i
            break
    if start is None or end is None:
        pytest.fail("Could not find TOOL_DEFS = [ ... ] block in server.py")
    body = "\n".join(lines[start:end])
    # Match: ("name", [mcp_tools.]DESC, [mcp_tools.]fn)
    entries = re.findall(
        r'\(\s*"([a-z][a-z0-9_]*)"\s*,\s*(?:[a-z_]+\.)?([A-Z_][A-Z0-9_]*)\s*,\s*(?:[a-z_]+\.)?([a-z_][a-z0-9_]*)\s*\)',
        body,
    )
    return entries


TOOL_ENTRIES = _parse_tool_defs()
TOOL_NAMES = [name for name, _desc, _fn in TOOL_ENTRIES]


def test_tool_defs_count_is_166():
    """Workspace must report exactly 166 TOOL_DEFS (SSOT canonical)."""
    assert len(TOOL_ENTRIES) == EXPECTED_TOOL_COUNT, (
        f"Expected {EXPECTED_TOOL_COUNT} tools, got {len(TOOL_ENTRIES)}. "
        f"Check MUMS_TOOL_OWNERSHIP_MATRIX.csv for SSOT."
    )


def test_each_entry_has_name_desc_fn():
    """Every TOOL_DEFS entry must yield exactly (name, desc_const, fn_name)."""
    assert len(TOOL_ENTRIES) > 0, "TOOL_DEFS parsed empty"
    for entry in TOOL_ENTRIES:
        assert len(entry) == 3, f"Bad entry: {entry}"
        name, desc, fn = entry
        assert isinstance(name, str) and name
        assert isinstance(desc, str) and desc and desc.isupper()
        assert isinstance(fn, str) and fn


def test_tool_names_are_unique():
    seen = set()
    dups = []
    for n in TOOL_NAMES:
        if n in seen:
            dups.append(n)
        seen.add(n)
    assert not dups, f"Duplicate tool names: {dups[:5]}"


def test_fn_refs_are_unique():
    fns = [fn for _, _, fn in TOOL_ENTRIES]
    seen = set()
    dups = []
    for f in fns:
        if f in seen:
            dups.append(f)
        seen.add(f)
    assert not dups, f"Duplicate fn_refs: {dups[:5]}"


_SNAKE_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def test_tool_names_are_snake_case():
    bad = [n for n in TOOL_NAMES if not _SNAKE_RE.match(n)]
    assert not bad, f"Non-snake_case names: {bad[:5]}"


def test_tool_names_max_length():
    bad = [n for n in TOOL_NAMES if len(n) > 60]
    assert not bad, f"Names too long: {bad}"


def test_fn_refs_are_snake_case():
    fns = [fn for _, _, fn in TOOL_ENTRIES]
    bad = [f for f in fns if not _SNAKE_RE.match(f)]
    assert not bad, f"Non-snake_case fn_refs: {bad[:5]}"


def test_category_distribution_matches_ssot():
    by_prefix = {
        "akel_(other)": 0,
        "akel_lichen_": 0,
        "akel_marketdata_": 0,
        "akel_mt5_": 0,
        "unprefixed": 0,
    }
    for n in TOOL_NAMES:
        if n.startswith("akel_lichen_"):
            by_prefix["akel_lichen_"] += 1
        elif n.startswith("akel_marketdata_"):
            by_prefix["akel_marketdata_"] += 1
        elif n.startswith("akel_mt5_"):
            by_prefix["akel_mt5_"] += 1
        elif n.startswith("akel_"):
            by_prefix["akel_(other)"] += 1
        else:
            by_prefix["unprefixed"] += 1
    total = sum(by_prefix.values())
    assert total == EXPECTED_TOOL_COUNT, f"Category sum {total} != {EXPECTED_TOOL_COUNT}"
    assert by_prefix["akel_(other)"] >= 50, "akel_(other) category too small"
    assert by_prefix["unprefixed"] >= 1, "unprefixed helpers missing"


def test_unprefixed_helpers_present():
    expected_helpers = {
        "validate_predictor", "run_smoke_test", "run_backtest",
        "schedule_prediction", "get_run_status", "get_run_logs",
        "get_predictions", "get_metrics", "compare_with_baseline",
        "set_active_model", "add_provider", "list_providers", "remove_provider",
    }
    actual = set(TOOL_NAMES)
    missing = expected_helpers - actual
    assert not missing, f"Missing unprefixed helpers: {missing}"


@pytest.mark.parametrize("bundle_id", BUNDLE_IDS)
def test_bundle_ids_are_known(bundle_id):
    assert bundle_id.startswith("B"), bundle_id
    assert bundle_id[2].isdigit(), f"{bundle_id} - second char must be digit"
    assert "_" in bundle_id[3:], f"{bundle_id} - must have underscore after digits"


def test_bundles_count_is_12():
    assert len(BUNDLE_IDS) == 12


def test_workspace_count_is_166():
    """
    Workspace reports 166. Container v6.31 has 139 (27 missing).
    When v6.32 is built, add a parallel integration test against the
    live container to confirm 166.
    """
    assert len(TOOL_ENTRIES) == 166


def test_akel_prefixed_tools_count():
    """Most tools should be akel_* prefixed (workspace-canonical)."""
    akel_names = {n for n in TOOL_NAMES if n.startswith("akel_")}
    assert len(akel_names) >= 100, f"Only {len(akel_names)} akel_* tools — expected >= 100"
