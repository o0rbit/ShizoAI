---
slug: mums-bootstrap-validate_kb
title: "mums-bootstrap-validate KB"
version: 0.1.0
cluster: D
cluster_label: "Bootstrap, Validation, Migration"
side_effect_class: "R0"
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-05 HermesStateInspector"
min_operator_clearance: 0
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-D", "operator-tool"]
---
# `mums-bootstrap-validate` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster D
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-05`
> Side-effect class: `R0_read_only`
> Operator clearance: 0+
> Scheduleable: true
> Triggers: chat, slash, cron
> Related skills: mums-bootstrap-init, mums-bootstrap-migrate
> Fail mode: continue

## Purpose

Dry-run validation of the 16 invariants from
  `MUMS_AGENT_ROSTER_PLAN.md` §11, without writing anything.

## Inputs

- `checks`: optional subset (default all)
  - `format`: `compact` | `matrix` | `grafana-deeplink`

## Outputs

- per-check verdict (PASS/FAIL/WARN)
  - count of hard rejects vs soft rejects
  - count of warnings
  - recommended actions

## Side effects

none (R0).

## Guardrails

_(see skill sheet)_

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-bootstrap-validate <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-bootstrap-validate"
  args: { ... }
  context: {agent_id: "<owner_agent>", clearance: 0}
```

The HermesExternalOrchestrator (M-12) routes this request. If
`` is non-empty, both cosign crews must respond before
execution.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
