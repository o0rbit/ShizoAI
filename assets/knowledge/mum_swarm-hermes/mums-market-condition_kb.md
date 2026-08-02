---
slug: mums-market-condition_kb
title: "mums-market-condition KB"
version: 0.1.0
cluster: A
cluster_label: "Status & Observation"
side_effect_class: "R0_R1"
owner_crew: "MUMS-C-F-01 MarketDataCrew"
owner_agent: "MUMS-A-F-01-09 ExchangeHealthWatcher"
min_operator_clearance: 0
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-A", "operator-tool"]
---
# `mums-market-condition` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster A
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-F-01`
> Owner agent: `MUMS-A-F-01-09`
> Side-effect class: `R0_read_only, R1_analysis_compute`
> Operator clearance: 0+
> Scheduleable: true
> Triggers: chat, slash, cron, market_event, time_window
> Related skills: mums-status, mums-execution-health
> Fail mode: continue

## Purpose

Current macro/regime snapshot.

## Inputs

- `scope`: `all` | `crypto` | `fx` | `equities` | `commodities`
  - `depth`: `summary` | `full`

## Outputs

- current regime classification (tradeus `detect_market_regime`)
  - fear & greed index
  - VIX, MOVE, crypto vol regime
  - top movers
  - sector rotation summary
  - cross-asset correlation shock
  - macro calendar upcoming

## Side effects

none (R0/R1).

## Guardrails

_(see skill sheet)_

## Failure modes

- regime flips within window → highlight + escalate to Level 2
  - VIX/MOVE spikes > threshold → Level 2

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-market-condition <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-market-condition"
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
