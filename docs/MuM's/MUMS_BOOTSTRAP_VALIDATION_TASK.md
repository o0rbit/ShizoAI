# MuM's Bootstrap Validation Task

> Status: implementation-ready spec
> Scope: the FIRST task that `mums_initiation_kickoff` triggers after apply
> Source anchors: `MUMS_INITIATION_KICKOFF_MCP_SPEC.md`,
> `MUMS_AGENT_ROSTER_PLAN.md` §11, `MUMS_CAPABILITY_BUNDLES.yaml` `verification_policy`

---

## 0. Why this task exists

`mums_initiation_kickoff` writes 321 agents + 27 crews + schedules + KB
references. After that write, we need to verify the swarm actually
works — not just that it was written. This task is the post-write smoke
test that:

- Confirms every agent loads its bundles without error
- Confirms every KB reference resolves
- Confirms every cross-crew activation is honored
- Confirms every R3/R4/R5 tool reaches the right owner
- Confirms every gatekeeper veto co-sign is wired
- Confirms the kill-switch receiver is reachable
- Confirms audit chain is intact
- Confirms schedule cron is valid
- Confirms matrix rooms exist
- Reports any drift vs expected invariants

This task is mandatory after every `apply=true` kickoff. It runs once
at bootstrap; if it passes, the swarm is declared alive.

---

## 1. Task identity

```yaml
---
id: MUMS_BOOTSTRAP_VALIDATION
version: 0.1.0
trigger: post_apply                # always after mums_initiation_kickoff
schedule_policy: once              # one-shot, not recurring
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-04 HermesPlanTaskLauncher
cosign_crews: [MUMS-C-M-02 ComplianceSecurity]
min_clearance: 0                   # system-triggered, no operator
side_effect_class: [R0_read_only, R2_append_only]
timeout_minutes: 30
fail_mode: critical
---
```

## 2. Inputs (auto-injected)

```yaml
inputs:
  run_id: <from kickoff output>
  template_set: <from kickoff input>
  roster_path: <importer write location>
  expected_agents: 321
  expected_crews: 27
  expected_kbs: 19
  expected_kb_paths: <list of KB files>
  audit_chain_anchor: <from kickoff audit_chain_hash>
```

## 3. Validation checks (12 categories)

The task runs these checks sequentially, in order. Each check produces
a `CheckResult` (PASS / FAIL / WARN) appended to the validation report.

### 3.1 Agent-load checks (read each agent's metadata)

```yaml
checks:
  - id: agent_metadata_loads
    description: Every agent's YAML/JSON metadata parses
    severity: hard
    tool: importer.read_agent
    args: {roster_path, all}
    expected: 321 succeed, 0 fail
    on_fail: REJECT_BOOTSTRAP

  - id: agent_bundles_resolve
    description: Every agent's bundles resolve to non-empty tool sets
    severity: hard
    tool: bundle_resolver.resolve
    args: {all_agents}
    expected: 321 succeed
    on_fail: REJECT_BOOTSTRAP

  - id: agent_tools_within_cap
    description: Per-agent tool count within tier cap (25/40/60)
    severity: hard
    tool: bundle_resolver.count_distinct_tools
    args: {all_agents}
    expected: 0 violations
    on_fail: REJECT_BOOTSTRAP

  - id: agent_xcrews_within_cap
    description: No agent has > 3 secondary crew activations
    severity: hard
    tool: roster.get_xcrews
    args: {all_agents}
    expected: 0 violations
    on_fail: REJECT_BOOTSTRAP

  - id: agent_kbs_resolve
    description: Every agent's KB references point to existing files
    severity: hard
    tool: kb_loader.exists
    args: {all_agent_kb_refs}
    expected: 0 missing
    on_fail: REJECT_BOOTSTRAP
```

### 3.2 Roster invariant checks

```yaml
  - id: roster_count_27_crews
    description: Total crew count = 27
    severity: hard
    expected: 27
    on_fail: REJECT_BOOTSTRAP

  - id: roster_count_321_agents
    description: Total agent count = 321
    severity: hard
    expected: 321
    on_fail: REJECT_BOOTSTRAP

  - id: roster_tier_distribution
    description: T1=81, T2=108, T3=132
    severity: hard
    expected: {T1: 81, T2: 108, T3: 132}
    on_fail: REJECT_BOOTSTRAP

  - id: roster_no_r4_on_t1
    description: No Tier-1 agent has R4 or R5 tools
    severity: hard
    expected: 0 violations
    on_fail: REJECT_BOOTSTRAP

  - id: roster_no_r4_on_t2
    description: No Tier-2 agent has R4 or R5 tools
    severity: hard
    expected: 0 violations
    on_fail: REJECT_BOOTSTRAP

  - id: roster_r4_only_on_m06
    description: R4 only on M-06 ExecutionDesk owner agents
    severity: hard
    expected: 0 violations
    on_fail: REJECT_BOOTSTRAP

  - id: roster_r5_only_on_m12
    description: R5 only on M-12 HermesExternalOrchestrator
    severity: hard
    expected: 0 violations
    on_fail: REJECT_BOOTSTRAP
```

### 3.3 Cross-crew activation checks

```yaml
  - id: xcrews_count_le_963
    description: Total cross-crew activations ≤ 963
    severity: hard
    expected: {le: 963}
    on_fail: REJECT_BOOTSTRAP

  - id: xcrews_no_consumer_r4_promotion
    description: No agent gets R4 promotion via consumer-crew activation
    severity: hard
    expected: 0 violations
    on_fail: REJECT_BOOTSTRAP

  - id: xcrews_no_duplicate
    description: No (agent, crew) pair appears twice
    severity: hard
    expected: 0 duplicates
    on_fail: REJECT_BOOTSTRAP
```

### 3.4 Approval chain checks

```yaml
  - id: kill_switch_reachable
    description: M-12-06 HermesKillSwitchReceiver has MUM-STOP handler
    severity: hard
    tool: hermes.kill_switch_probe
    expected: PONG within 5s
    on_fail: REJECT_BOOTSTRAP

  - id: veto_chain_complete
    description: Every R4 action has M-01 + M-02 co-sign path
    severity: hard
    tool: roster.find_r4_agents
    expected: 100% coverage
    on_fail: REJECT_BOOTSTRAP

  - id: escalation_paths_present
    description: Every Tier-3 owner has escalation_policy_kb reference
    severity: hard
    expected: 100% coverage
    on_fail: REJECT_BOOTSTRAP
```

### 3.5 Audit chain checks

```yaml
  - id: audit_chain_intact
    description: Audit chain from kickoff anchor to now is unbroken
    severity: hard
    tool: journal_audit.verify_chain
    args: {from: audit_chain_anchor}
    expected: PASS
    on_fail: REJECT_BOOTSTRAP

  - id: audit_chain_signers_present
    description: All signers (M-04-02 + M-02-08) are reachable
    severity: hard
    expected: 2/2 reachable
    on_fail: REJECT_BOOTSTRAP
```

### 3.6 Schedule checks

```yaml
  - id: schedule_cron_valid
    description: Every schedule cron string parses and fires next within 7d
    severity: warn
    tool: schedule.parse_cron
    expected: 0 unparseable, 0 unfired-in-7d
    on_fail: WARN

  - id: schedule_owner_agent_exists
    description: Every schedule references an existing agent
    severity: hard
    expected: 100% coverage
    on_fail: REJECT_BOOTSTRAP
```

### 3.7 Matrix room checks

```yaml
  - id: report_room_exists
    description: report_room from kickoff exists and is joinable
    severity: warn
    expected: PASS
    on_fail: WARN

  - id: incident_room_template_exists
    description: Incident room template (`!mums-incident-{date}`) is creatable
    severity: warn
    expected: PASS
    on_fail: WARN
```

### 3.8 Heartbeat checks

```yaml
  - id: swarm_heartbeat_alive
    description: Every crew's heartbeat agent responded within 60s
    severity: hard
    tool: hermes.crew_heartbeat
    args: {crews: 27, timeout_s: 60}
    expected: 27/27 alive
    on_fail: REJECT_BOOTSTRAP

  - id: per_agent_last_seen_within_5min
    description: Every agent last_seen within 5 minutes
    severity: hard
    expected: 321/321
    on_fail: REJECT_BOOTSTRAP
```

### 3.9 KB integrity checks

```yaml
  - id: kb_files_present
    description: Every KB the swarm references exists on disk
    severity: hard
    expected: all_present
    on_fail: REJECT_BOOTSTRAP

  - id: kb_frontmatter_valid
    description: Every KB has valid frontmatter (source/audience/owner/cadence)
    severity: warn
    expected: 0 invalid
    on_fail: WARN

  - id: kb_no_orphan
    description: No KB has zero references in MUMS_KB_AGENT_ASSIGNMENT_MATRIX.csv
    severity: warn
    expected: 0 orphans
    on_fail: WARN
```

### 3.10 Migration checks (if helge_v1_migration=true)

```yaml
  - id: helge_v1_agents_promoted
    description: All 53 v1 agents were promoted to MuM's slots
    severity: warn
    expected: 53
    on_fail: WARN

  - id: helge_v1_knowledge_preserved
    description: All v1 KB references were preserved in MuM's agents
    severity: warn
    expected: 100% preservation
    on_fail: WARN
```

### 3.11 Cost / budget checks

```yaml
  - id: projected_daily_cost_within_budget
    description: Projected daily LLM cost ≤ operator-set budget
    severity: warn
    tool: cost.project
    args: {model_tiers}
    expected: cost ≤ budget
    on_fail: WARN

  - id: storage_projected_within_budget
    description: Projected storage usage ≤ operator-set budget
    severity: warn
    tool: storage.project
    expected: usage ≤ budget
    on_fail: WARN
```

### 3.12 Final synthesis

```yaml
  - id: synthesize_validation_report
    description: Roll up all check results into single report
    severity: always
    outputs:
      - bootstrap_validation_report.md
      - bootstrap_validation_report.json
    on_complete: post_to_matrix_report_room
```

---

## 4. Output schema

```yaml
output:
  task_id: MUMS_BOOTSTRAP_VALIDATION
  run_id: <inherited from kickoff>
  started_at: <ISO timestamp>
  finished_at: <ISO timestamp>
  duration_seconds: <int>

  verdict: PASS | SOFT_REJECT | REJECT

  check_results:
    - check_id: <string>
      description: <string>
      status: PASS | FAIL | WARN
      detail: <string>
      duration_ms: <int>

  hard_fail_count: <int>
  warn_count: <int>
  pass_count: <int>

  remediation_steps:
    - <for each FAIL, a concrete next action>

  artifacts:
    - path: assets/megalodon/docs/MUMS_BOOTSTRAP_VALIDATION_REPORT.md
      bytes: <int>
    - path: assets/megalodon/docs/MUMS_BOOTSTRAP_VALIDATION_REPORT.json
      bytes: <int>

  report_room: <from kickoff>
  report_message_id: <after post>
  audit_chain_hash: <after write>
```

---

## 5. Failure handling

### 5.1 Hard fail (REJECT)

The task fails with `verdict=REJECT`. Effects:

1. Auto-declare incident with severity `sev1`.
2. Write the validation report to `report_room`.
3. Append audit chain entry with `result=failed`.
4. Engage `mums-pause-execution` automatically (R4 blocked, paper-only).
5. Operator notification: Level 5 to all channels.
6. The kickoff is NOT considered successful; remediation required.

Common hard fails:

| Fail                                      | Likely cause                                |
|-------------------------------------------|---------------------------------------------|
| roster_count_321_agents FAIL             | Importer write missing agents               |
| agent_metadata_loads FAIL                | YAML/JSON parse error                       |
| agent_bundles_resolve FAIL               | Bundle ID not in registry                   |
| agent_kbs_resolve FAIL                   | KB file missing on disk                     |
| roster_no_r4_on_t1 FAIL                  | Side-effect leak                            |
| kill_switch_reachable FAIL                | HermesExternalOrchestrator unreachable       |
| swarm_heartbeat_alive FAIL               | Swarm runtime not started                    |
| audit_chain_intact FAIL                  | Storage or signing failure                  |

### 5.2 Soft fail (SOFT_REJECT)

The task completes with `verdict=SOFT_REJECT`. Effects:

1. Validation report written.
2. Warn-level incident auto-declared.
3. Swarm is alive; soft warnings are non-blocking.
4. Operator notified; remediation at next review.

Common soft fails:

| Fail                                       | Likely cause                             |
|--------------------------------------------|------------------------------------------|
| kb_frontmatter_valid FAIL                  | KB file missing metadata                  |
| kb_no_orphan FAIL                          | KB has no agent references               |
| schedule_cron_valid FAIL                   | Cron expression typo                     |
| report_room_exists FAIL                   | Matrix room not yet created              |
| projected_daily_cost_within_budget FAIL    | Model tier assignment too heavy         |
| helge_v1_agents_promoted FAIL              | Some v1 agents not migrated              |

### 5.3 Pass

The task completes with `verdict=PASS`. Effects:

1. Validation report written.
2. Audit chain entry with `result=success`.
3. Swarm is officially declared alive.
4. First scheduled `mums-daily-digest` will fire next business day.

---

## 6. Implementation

### 6.1 Task runner (skeleton)

```python
# app/tasks/bootstrap_validation.py
import asyncio
import logging
from datetime import datetime, timezone
from app.models.bootstrap_validation import (
    BootstrapValidationInput, BootstrapValidationOutput,
    CheckResult, Verdict,
)
from app.services.check_runner import CheckRunner
from app.services.reporter import Reporter
from app.errors import MUMSBootstrapFail

log = logging.getLogger("mums.bootstrap_validation")

async def run_bootstrap_validation_task(
    params: BootstrapValidationInput
) -> BootstrapValidationOutput:
    started_at = datetime.now(timezone.utc)
    log.info(f"[{params.run_id}] bootstrap validation starting")

    runner = CheckRunner()
    check_results: list[CheckResult] = []

    # Run all 12 check categories in sequence
    check_groups = [
        ("agent_load", agent_load_checks),
        ("roster_invariants", roster_invariant_checks),
        ("xcrews", xcrew_checks),
        ("approval_chains", approval_chain_checks),
        ("audit_chain", audit_chain_checks),
        ("schedules", schedule_checks),
        ("matrix", matrix_checks),
        ("heartbeat", heartbeat_checks),
        ("kb_integrity", kb_integrity_checks),
        ("migration", migration_checks),
        ("cost_budget", cost_budget_checks),
    ]

    for group_name, checks in check_groups:
        for check in checks:
            try:
                result = await runner.run(check, params)
                check_results.append(result)
            except Exception as e:
                log.error(f"[{params.run_id}] check {check.id} crashed: {e}")
                check_results.append(CheckResult(
                    check_id=check.id,
                    description=check.description,
                    status="FAIL",
                    detail=f"check crashed: {e}",
                    duration_ms=0,
                ))

    # Synthesize verdict
    hard_fails = [r for r in check_results if r.status == "FAIL" and check.severity == "hard"]
    soft_warns = [r for r in check_results if r.status == "WARN" or
                  (r.status == "FAIL" and check.severity == "warn")]
    passes = [r for r in check_results if r.status == "PASS"]

    if hard_fails:
        verdict = Verdict.REJECT
        await engage_pause_execution(reason="bootstrap validation hard fail")
        await declare_incident(severity="sev1", title="Bootstrap validation failed")
    elif soft_warns:
        verdict = Verdict.SOFT_REJECT
        await declare_incident(severity="sev3", title="Bootstrap validation soft warnings")
    else:
        verdict = Verdict.PASS

    # Write artifacts
    finished_at = datetime.now(timezone.utc)
    output = BootstrapValidationOutput(
        task_id="MUMS_BOOTSTRAP_VALIDATION",
        run_id=params.run_id,
        started_at=started_at,
        finished_at=finished_at,
        duration_seconds=(finished_at - started_at).total_seconds(),
        verdict=verdict,
        check_results=check_results,
        hard_fail_count=len(hard_fails),
        warn_count=len(soft_warns),
        pass_count=len(passes),
        remediation_steps=[
            f"Fix {r.check_id}: {r.detail}" for r in hard_fails
        ],
        artifacts=[],
        report_room=params.report_room,
    )

    # Persist + post
    reporter = Reporter(params.report_room)
    await reporter.persist_validation_report(output)
    await reporter.post_matrix(output)
    await reporter.append_audit_chain(output)

    return output
```

### 6.2 Integration with kickoff

The kickoff tool launches this task after apply:

```python
# In mums_initiation_kickoff:
if params.apply:
    from app.tasks.bootstrap_validation import run_bootstrap_validation_task
    validation_input = BootstrapValidationInput(
        run_id=run_id,
        template_set=params.template_set,
        roster_path=importer.roster_path,
        report_room=params.report_room,
        ...
    )
    validation_output = await run_bootstrap_validation_task(validation_input)
    # If REJECT, the kickoff result must reflect this
    if validation_output.verdict == "REJECT":
        return MUMS_INITIATION_OUTPUT(
            ...,
            verdict="REJECT",
            bootstrap_validation_task_status="failed",
            next_required_action="Bootstrap validation failed; see task report",
        )
```

---

## 7. Test scenarios

### 7.1 Happy path

```python
async def test_bootstrap_validation_passes():
    # After successful kickoff, run validation
    out = await run_bootstrap_validation_task(success_input)
    assert out.verdict == "PASS"
    assert out.hard_fail_count == 0
    assert out.pass_count >= 30  # 12 categories, ~30 checks
```

### 7.2 Missing agent

```python
async def test_bootstrap_validation_missing_agent():
    # Mock importer to write only 320 agents
    out = await run_bootstrap_validation_task(failure_input)
    fail = next(r for r in out.check_results if r.check_id == "roster_count_321_agents")
    assert fail.status == "FAIL"
    assert out.verdict == "REJECT"
```

### 7.3 KB reference broken

```python
async def test_bootstrap_validation_missing_kb():
    # Mock KB loader to return missing for one slug
    out = await run_bootstrap_validation_task(failure_input)
    fail = next(r for r in out.check_results if r.check_id == "agent_kbs_resolve")
    assert fail.status == "FAIL"
    assert "numerology_mums_kb" in fail.detail
```

### 7.4 R4 leak to Tier-1

```python
async def test_r4_leak_to_tier1():
    out = await run_bootstrap_validation_task(leaked_input)
    fail = next(r for r in out.check_results if r.check_id == "roster_no_r4_on_t1")
    assert fail.status == "FAIL"
    assert "MUMS-A-F-XX-YY" in fail.detail
```

---

## 8. Output artifacts

### 8.1 Markdown report

`assets/megalodon/docs/MUMS_BOOTSTRAP_VALIDATION_REPORT.md` contains:

```markdown
# MuM's Bootstrap Validation Report

**Run ID**: <uuid>
**Template set**: mums-v0.1-megalodon
**Started**: <ISO>
**Finished**: <ISO>
**Duration**: <seconds>s
**Verdict**: PASS | SOFT_REJECT | REJECT

## Summary

- Hard fails: N
- Soft warnings: N
- Passes: N

## Hard Fails

| Check ID | Description | Detail |
|----------|-------------|--------|
| ...      | ...         | ...    |

## Soft Warnings

| Check ID | Description | Detail |
|----------|-------------|--------|
| ...      | ...         | ...    |

## Passes

- 12 categories × ~3 checks each = ~36 passes

## Remediation

For each hard fail:
1. <concrete next step>

## Artifacts

- Markdown: this file
- JSON: `MUMS_BOOTSTRAP_VALIDATION_REPORT.json`
- Audit chain hash: <hash>
```

### 8.2 JSON report

`assets/megalodon/docs/MUMS_BOOTSTRAP_VALIDATION_REPORT.json`:

```json
{
  "task_id": "MUMS_BOOTSTRAP_VALIDATION",
  "run_id": "...",
  "started_at": "...",
  "finished_at": "...",
  "verdict": "PASS",
  "check_results": [...],
  "hard_fail_count": 0,
  "warn_count": 0,
  "pass_count": 36,
  "audit_chain_hash": "..."
}
```

---

## 9. Operator flow

After `mums_initiation_kickoff` returns:

1. **If kickoff `verdict=PASS`**:
   - Operator checks the post-to-Matrix bootstrap report.
   - Reads `MUMS_BOOTSTRAP_VALIDATION_REPORT.md` (auto-posted).
   - If `verdict=PASS`: swarm is alive. Move on.
   - If `verdict=SOFT_REJECT`: review warnings at next `mums-weekly-strategy`.
   - If `verdict=REJECT`: incident already declared. Read remediation.
     Decide whether to fix-and-retry or roll back.

2. **If kickoff `verdict=SOFT_REJECT`**:
   - Same as PASS but with explicit override acknowledgment.

3. **If kickoff `verdict=REJECT`**:
   - The kickoff itself rejected. Read the `mcp_server_health` + `invariants`
     list to find the cause.
   - Fix and re-invoke with `dry_run=false, apply=true`.

---

## 10. Implementation milestones

Total: ~1-2 weeks of focused engineering.

1. **M0 — Task skeleton + runner** (1 day)
2. **M1 — Agent-load checks** (1 day)
3. **M2 — Roster invariant checks** (1-2 days)
4. **M3 — Xcrew checks** (0.5 day)
5. **M4 — Approval-chain checks** (1 day)
6. **M5 — Audit-chain checks** (1 day)
7. **M6 — Schedule + matrix checks** (0.5 day)
8. **M7 — Heartbeat checks** (1 day)
9. **M8 — KB integrity checks** (0.5 day)
10. **M9 — Migration + cost/budget checks** (0.5 day)
11. **M10 — Report persistence + audit append** (1 day)
12. **M11 — Hardening + integration tests** (2-3 days)

---

## 11. See also

- `MUMS_INITIATION_KICKOFF_MCP_SPEC.md` — kickoff spec
- `MUMS_AGENT_ROSTER_PLAN.md` §11 — 16 invariants
- `MUMS_KNOWLEDGE_BASES.md` — KB architecture
- `roster_invariants_kb` — operational invariants
- `kill_switch_protocol_kb` — auto-pause behavior on validation fail