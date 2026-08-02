---
slug: mums-blast-radius_kb
title: "mums-blast-radius KB"
version: 0.1.0
cluster: H
cluster_label: "Risk Veto & Blast Radius"
side_effect_class: "R0_R1"
owner_crew: "MUMS-C-M-01 RiskPortfolio"
owner_agent: "MUMS-A-M-01-08 RiskReportDrafter"
min_operator_clearance: 1
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-H", "operator-tool"]
---
# `mums-blast-radius` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster H
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-01`
> Owner agent: `MUMS-A-M-01-08`
> Side-effect class: `R0_read_only, R1_analysis_compute`
> Operator clearance: 1+
> Scheduleable: true
> Triggers: chat, slash, cron
> Related skills: mums-pause-execution, mums-resume-execution,
                 mums-risk-veto, mums-xcrew-add, mums-schedule
> Fail mode: escalate

## Purpose

Pre-flight blast-radius check before any risky action.

## Inputs

- `proposed_action`: one of:

## Outputs

- estimated P&L impact (1h / 24h / 7d)
  - estimated VaR change
  - estimated drawdown risk
  - affected strategies count
  - affected positions count
  - worst-case slippage estimate
  - **verdict**: `GREEN` | `YELLOW` | `RED`
  - recommended operator action

## Side effects

none (R0/R1).

## Guardrails

- mandatory before any R3/R5 action that touches the swarm
  - mandatory before `mums-resume-execution`
  - mandatory before `mums-promote-strategy`

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-blast-radius <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-blast-radius"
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
