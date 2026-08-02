---
slug: mums-monthly-postmortem_kb
title: "mums-monthly-postmortem KB"
version: 0.1.0
cluster: E
cluster_label: "Daily / Weekly / Monthly Rhythm"
side_effect_class: "R0_R2_R3"
owner_crew: "MUMS-C-M-11 CockpitComms"
owner_agent: "MUMS-A-M-11-10 CrisisBriefingAuthor"
min_operator_clearance: 2
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-E", "operator-tool"]
---
# `mums-monthly-postmortem` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster E
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-11`
> Owner agent: `MUMS-A-M-11-10`
> Side-effect class: `R0_read_only, R2_append_only, R3_state_write`
> Operator clearance: 2+
> Scheduleable: true
> Triggers: cron, time_window
> Related skills: mums-weekly-strategy, mums-trace, mums-audit-trail,
                 mums-incident-replay
> Fail mode: critical

## Purpose

Monthly deep postmortem + audit-chain integrity check.

## Inputs

- `month`: `YYYY-MM` (default current)
  - `format`: `matrix` | `markdown` | `pdf` | `grafana-deeplink`

## Outputs

- monthly P&L per venue/strategy
  - monthly VaR breach history
  - monthly incident timeline (Level ≥ 3)
  - audit-chain integrity check result
  - cold-storage archive verification
  - top 10 lessons-learned (LLM-extracted from trace digests)
  - recommended roster adjustments
  - recommended schedule/trigger adjustments

## Side effects

R2 + R3 (creates archive entry on Spherion).

## Guardrails

- default cron: `0 10 * * SUN#1` first Sunday of month
  - JournalAudit cosign required to commit archive
  - missing archive → critical fail

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-monthly-postmortem <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-monthly-postmortem"
  args: { ... }
  context: {agent_id: "<owner_agent>", clearance: 2}
```

The HermesExternalOrchestrator (M-12) routes this request. If
`MUMS-C-M-04 JournalAudit` is non-empty, both cosign crews must respond before
execution.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
