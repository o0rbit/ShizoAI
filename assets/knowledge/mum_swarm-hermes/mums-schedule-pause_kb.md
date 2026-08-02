---
slug: mums-schedule-pause_kb
title: "mums-schedule-pause KB"
version: 0.1.0
cluster: C
cluster_label: "Schedule & Trigger Management"
side_effect_class: "R3"
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-01 HermesScheduleCurator"
min_operator_clearance: 1
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-C", "operator-tool"]
---
# `mums-schedule-pause` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster C
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-01`
> Side-effect class: `R3_state_write`
> Operator clearance: 1+
> Scheduleable: false
> Triggers: chat, slash
> Related skills: mums-schedule, mums-emergency-stop
> Fail mode: abort

## Purpose

Pause one or all schedules without deleting them.

## Inputs

- `task_id`: optional (omit for "all")
  - `reason`: human-readable
  - `until`: ISO timestamp (optional; default indefinite)

## Outputs

- paused schedule IDs
  - ETA of next would-be fires

## Side effects

R3 — flips `enabled=false` on schedule record.

## Guardrails

_(see skill sheet)_

## Failure modes

- trying to pause a non-existent schedule → reject
  - trying to pause `mums-emergency-stop` schedule → reject (always-on)

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-schedule-pause <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-schedule-pause"
  args: { ... }
  context: {agent_id: "<owner_agent>", clearance: 1}
```

The HermesExternalOrchestrator (M-12) routes this request. If
`` is non-empty, both cosign crews must respond before
execution.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
