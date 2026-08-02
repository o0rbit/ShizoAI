---
slug: mums-execution-health_kb
title: "mums-execution-health KB"
version: 0.1.0
cluster: A
cluster_label: "Status & Observation"
side_effect_class: "R0"
owner_crew: "MUMS-C-M-06 ExecutionDesk"
owner_agent: "MUMS-A-M-06-09 ExecutionLatencyMonitor"
min_operator_clearance: 0
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-A", "operator-tool"]
---
# `mums-execution-health` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster A
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-06`
> Owner agent: `MUMS-A-M-06-09`
> Side-effect class: `R0_read_only`
> Operator clearance: 0+
> Scheduleable: true
> Triggers: chat, slash, cron, circuit
> Related skills: mums-status, mums-data-quality, mums-incident-declare
> Fail mode: escalate

## Purpose

Per-venue broker/bot/Hummingbot liveness.

## Inputs

- `venue`: `all` | `binance` | `kraken` | `bybit` | `alpaca` | `ibkr`

## Outputs

- last order timestamp per venue
  - fill rate over `since`
  - average latency
  - error rate by class
  - Hummingbot bot states
  - MT5 connection state
  - paper venue divergence vs live
  - heartbeat age

## Side effects

none (R0).

## Guardrails

_(see skill sheet)_

## Failure modes

- any heartbeat older than 5 min → Level 2
  - error rate > 5% → Level 3 + auto-suggest pause
  - latency p99 > 2× baseline → Level 2

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-execution-health <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-execution-health"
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
