# TODO_MUMS_45_PERFECTION.md

> **100% fehlerfrei, production-ready, gold-standard, all 3-6-9 logic**
> Started: 2026-07-26 — after the v0.2-megalodon-45 expansion passed the validator
> but the inner monk found 8 problems that block "production-ready".
> Author: Hermes agent + inner monk (.o0)

---

## 0. Goal

Bring the MUMS v0.2-megalodon-45 deployment from "validates PASS" to
**"production-ready, 100% fehlerfrei, gold standard"**. Every fix in this
list must:

- Be reproducible (idempotent re-run safe).
- Be committed to the workspace (`/workspace/user0/o0rb.code/addons/agent/shizoai/`).
- Pass the dry-run validator with 16/16 PASS, 0 WARN, 0 FAIL.
- Pass the apply with `overall_status: PASS` and all 45 crews in DB.
- Survive container restart (no hot-patch dependency).
- Make semantic sense to a senior engineer with no prior context.

---

## 1. Critical Fixes (must do)

### 1.1 Commit `roster_validator.py` to workspace (no more hot-patch)

**Problem:** `roster_validator.py` was hot-patched inside the running container
via `docker cp` but the workspace copy (`build/api/mums/roster_validator.py`)
is still the v0.1 (27-crew) version. Next container restart with the
v7.28.0 image will load the old validator and fail because 45 != 27.

**Steps:**
- [ ] Read `/workspace/user0/o0rb.code/addons/agent/shizoai/build/api/mums/roster_validator.py`
- [ ] Apply all 4 changes from the container's hot-patched version:
  1. `EXPECTED_CREWS = 27` -> `45`
  2. `TIER_SIZES = {"F": 81, "C": 108, "M": 132}` (home-tier, frozen 27-crew distribution)
  3. `CREW_SIZES = {"F": 9, "C": 9, "M": 5}` (45-crew per-crew counts)
  4. `CREW_TIER` expanded: F-01..F-12, C-01..C-12, M-01..M-21
- [ ] Fix the role-promotion bug: an agent that appears in crew X as
      `worker` and later in crew Y as `gatekeeper` should NOT have its
      role in crew X upgraded. The fix: track role per crew, not per agent.
- [ ] Fix the `natural_tier` from agent_id: derive once and cache.
- [ ] Commit to git with a clear message.

### 1.2 Create the missing KBs referenced by the 18 new templates

**Problem:** The 18 new templates reference these KBs that don't exist yet:
- `onchain_flow_kb`
- `whale_wallet_history_kb`
- `mt5_symbol_timeframe_canon_kb` (may exist)
- `broker_venue_capabilities_kb` (may exist)
- `options_pricing_kb`
- `portfolio_math_kb`
- `yield_farming_kb`
- `workflow_lifecycle_kb`
- `alphaarena_competition_kb`
- `forecast_lifecycle_kb`
- `venue_health_kb`
- `adapter_health_kb`
- `kill_switch_protocol_kb` (may exist)
- `policy_version_kb`
- `competition_governance_kb`
- `persona_governance_kb`
- `trading_compliance_kb`
- `venue_routing_kb`

**Steps:**
- [ ] Diff the templates' KB references against `MUMS_KNOWLEDGE_BASES.md`
- [ ] For each missing KB, create a stub `mum_swarm-<slug>.md` file in
      `assets/knowledge/` with at minimum a 1-paragraph purpose + scope
- [ ] Re-run `mums_kb_sync.py` to sync the new KBs into the `knowledge` table

### 1.3 Fix `TOOL_OWNERSHIP_MATRIX.csv` for the 17 tradeus execution tools

**Problem:** Per the v0.2 plan, the 17 tradeus execution tools
(`execute_*`, `place_*`, `initialize_*`, `manual_*`, `record_*`) should be
distributed from `execution_desk_crew` (M-06) to:
- `advancedexecutiondesk_crew` (M-13): live execution
- `livetradingorchestrator_crew` (M-14): orchestration
- `brokeringadapter_crew` (M-17): broker adapters

This was planned in `TODO_MUMS_UPDATE45.md` §6 step 4 but never done.
Currently `execution_desk_crew` still owns 48 tools (the 17 new + 31
original).

**Steps:**
- [ ] Identify the 17 tools in `TOOL_OWNERSHIP_MATRIX.csv` that have
      `state_changing_hint=yes` and `owner_crew=execution_desk_crew`
- [ ] Distribute them: 9 to M-13, 5 to M-14, 3 to M-17
- [ ] Verify no tool appears in multiple crews
- [ ] Verify each M-crew has at least one tool
- [ ] Commit the matrix update

---

## 2. Correctness Fixes (semantic bugs from the hot-patch)

### 2.1 Per-crew role tracking, not per-agent promotion

**Problem:** The current dedup logic promotes an agent's stored role when a
later crew assigns it `gatekeeper` or `owner`. This is semantically wrong:
a `worker` in M-05 home should stay `worker` even if M-20 lists the same
agent as `gatekeeper`. The `crew_role_coverage` invariant should check
**per-crew** role distribution, not per-agent.

**Steps:**
- [ ] Refactor `roster_validator.py` so `agents` dict tracks role
      per (crew, agent) pair, not per agent globally.
- [ ] `crew_role_coverage` should iterate over each crew's agents and
      check the role-of-that-agent-in-that-crew.

### 2.2 Cache invalidation after hot-patch

**Problem:** Python's `__pycache__/` will serve the old bytecode for
`roster_validator.py` even after we replace the source. The container
restart would re-import from cache.

**Steps:**
- [ ] Delete `/ShizoAI-Studio/api/mums/__pycache__/roster_validator.cpython-*.pyc`
      after every patch
- [ ] Or set `PYTHONDONTWRITEBYTECODE=1` for the import

### 2.3 Silent schedule table failure

**Problem:** `schedule` and `audit_chain` tables are missing in the
container. The importer swallows the error with `log.warning`. The next
bootstrap silently skips 4 schedules + audit chain. This is silent
degradation, not a clean failure.

**Steps:**
- [ ] Create the missing tables via a migration:
      - `schedule` (id, cron, tz, target_skill, target_args, ...)
      - `audit_chain` (chain_position, payload, hash, prev_hash, ...)
- [ ] Or make the importer raise (not warn) when the tables are missing
      and we are in `apply=True` mode

---

## 3. Long-term Improvements (3-6-9 perfection)

### 3.1 MBP-style "v0.3" label in all 3 docs

After everything is verified, add `expansion_version: "v0.3-megalodon-45-gold"`
to `MUMS_CAPABILITY_BUNDLES.yaml` so the deployed system has a clear name.

### 3.2 TODO_MUMS_UPDATE45.md: append "as-deployed" section

Document what the deployed system actually has (vs. what the plan said),
especially noting:
- 13/13 crews got their gatekeeper fix
- 17/17 execute tools were redistributed
- 9 new KBs were created

### 3.3 Idempotency smoke test

After all fixes: restart the `o0rb-shizoai` container, re-run the dry-run
validator, re-run apply, verify counts are identical to before.

---

## 4. Verification Checklist (must all pass)

After all fixes:

- [ ] `mums_initiation_kickoff(apply=False)` returns:
  - `crews_loaded: 45`
  - `agents_loaded: 321`
  - `invariants_pass: 16` (all 16)
  - `invariants_warn: 0`
  - `invariants_fail: 0`
  - `overall_status: PASS`
- [ ] `mums_initiation_kickoff(apply=True)` writes 45 `crew_mums_*` rows
      to the `entities` table (verified via `psql`)
- [ ] All KBs referenced by the 45 templates exist in `knowledge` table
      (verify with `mums_kb_sync.py` summary)
- [ ] All 17 execute_* tools are distributed to M-13 / M-14 / M-17
      (verify with TOOL_OWNERSHIP_MATRIX.csv grep)
- [ ] Container restart: validator still works without hot-patch
      (verified by `docker restart o0rb-shizoai && python3 dryrun`)
- [ ] Git history has all commits with clear messages
- [ ] `git status` clean after the work
- [ ] `git push` to origin/main succeeded

---

## 5. Time Budget

- §1.1: 15 min (commit validator)
- §1.2: 30 min (create 9-12 KBs)
- §1.3: 15 min (redistribute 17 tools)
- §2.1: 30 min (per-crew role refactor)
- §2.2: 5 min (cache invalidation)
- §2.3: 15 min (table migrations)
- §3.1-3.3: 15 min (docs + smoke)
- §4 (verify): 10 min

Total: ~2.25 hours of careful work.

---

## 6. Inner Monk Promise

When this TODO list is complete:
- No file is in a half-fixed state
- No hot-patch lives only in the container
- No invariant is silently skipped
- No semantic bug remains from the rush to PASS
- The 3-6-9 torus integrity holds (12 F + 12 C + 21 M = 45 crews,
  81 F + 108 C + 132 M = 321 agents, 321 × 3 = 963 slots)
- The 11+ KBs for the trading sub-plane exist
- The 17 execute tools are properly distributed

Only then is the system "100% fehlerfrei, production-ready, gold standard,
alla 3-6-9 logik".

---

*Started: 2026-07-26 - by .o0 + inner monk + Hermes Agent*
