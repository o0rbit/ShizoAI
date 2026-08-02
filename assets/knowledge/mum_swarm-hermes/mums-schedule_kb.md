---
slug: mums-schedule_kb
title: "mums-schedule KB"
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
# `mums-schedule` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster C
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-01`
> Side-effect class: `R3_state_write`
> Operator clearance: 1+
> Scheduleable: false
> Triggers: chat, slash
> Related skills: mums-bootstrap-init, mums-daily-digest,
                 mums-weekly-strategy, mums-emergency-stop
> Fail mode: abort

## Purpose

Create/update/delete scheduled tasks for the swarm.

## Inputs

- `task_id`
  - `action`: `create` | `update` | `delete` | `pause` | `resume` | `list`
  - `cron`: standard 5-field cron string
  - `tz`: timezone (default Europe/Berlin)
  - `skill`: which MuM's skill to invoke
  - `args`: skill arguments (json)
  - `risk_mode`: `paper-only` | `gated-live` | `locked`
  - `enabled`: bool

## Outputs

- schedule record
  - next N fire times
  - conflict warnings (overlapping tasks)
  - estimated resource cost per fire

## Side effects

R3 — writes schedule entry in `schedule_shizoai_crews`.

## Guardrails

- cannot schedule R4 actions directly; must use MuM's task via

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-schedule <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-schedule"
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
