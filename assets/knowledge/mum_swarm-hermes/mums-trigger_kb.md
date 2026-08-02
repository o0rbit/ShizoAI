---
slug: mums-trigger_kb
title: "mums-trigger KB"
version: 0.1.0
cluster: C
cluster_label: "Schedule & Trigger Management"
side_effect_class: "R3"
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-02 HermesTriggerCurator"
min_operator_clearance: 2
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-C", "operator-tool"]
---
# `mums-trigger` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster C
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-02`
> Side-effect class: `R3_state_write`
> Operator clearance: 2+
> Scheduleable: false
> Triggers: chat, slash
> Related skills: mums-schedule, mums-blast-radius
> Fail mode: escalate

## Purpose

Define event-based triggers (price, VIX, RSS hit, drawdown).

## Inputs

- `trigger_id`
  - `source`: `price` | `vix` | `move` | `fear-greed` | `rss-keyword`

## Outputs

- trigger record
  - estimated alert volume
  - pre-flight risk veto result

## Side effects

R3.

## Guardrails

- critical triggers auto-pause R4 unless `risk_mode=gated-live`
  - max 100 active triggers
  - requires RiskPortfolio cosign

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-trigger <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-trigger"
  args: { ... }
  context: {agent_id: "<owner_agent>", clearance: 2}
```

The HermesExternalOrchestrator (M-12) routes this request. If
`MUMS-C-M-01 RiskPortfolio` is non-empty, both cosign crews must respond before
execution.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
