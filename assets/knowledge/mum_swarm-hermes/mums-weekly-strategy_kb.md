---
slug: mums-weekly-strategy_kb
title: "mums-weekly-strategy KB"
version: 0.1.0
cluster: E
cluster_label: "Daily / Weekly / Monthly Rhythm"
side_effect_class: "R0_R2"
owner_crew: "MUMS-C-M-11 CockpitComms"
owner_agent: "MUMS-A-M-11-09 WeeklyStrategyDigestAuthor"
min_operator_clearance: 1
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-E", "operator-tool"]
---
# `mums-weekly-strategy` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster E
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-11`
> Owner agent: `MUMS-A-M-11-09`
> Side-effect class: `R0_read_only, R2_append_only`
> Operator clearance: 1+
> Scheduleable: true
> Triggers: cron, time_window
> Related skills: mums-status, mums-trace, mums-rhythm-summary,
                 mums-daily-digest, mums-blast-radius
> Fail mode: escalate

## Purpose

Weekly strategy review with promotion/demotion candidates.

## Inputs

- `scope`: `swarm` | `crew:<id>` | `bundle:<id>`
  - `week`: ISO week (default current)
  - `format`: `matrix` | `markdown` | `pdf`
  - `include_strategies`: bool
  - `include_promotions`: bool

## Outputs

- per-strategy P&L, Sharpe, max drawdown, win rate
  - per-strategy vs benchmark
  - per-crew contribution to P&L
  - top 5 promotion candidates (paper → live)
  - top 5 demotion candidates (live → paper)
  - top 5 decommission candidates (off)
  - strategy correlation matrix
  - capacity / liquidity warnings
  - recommended risk budget adjustments

## Side effects

R2 — appends to audit + Spherion.

## Guardrails

- default cron: `0 10 * * 6` Saturday Europe/Berlin
  - requires operator clearance 1 to view raw trace data
  - promotion candidates require `mums-promote-strategy` follow-up

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-weekly-strategy <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-weekly-strategy"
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
