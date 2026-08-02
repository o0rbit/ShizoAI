---
slug: mums-data-quality_kb
title: "mums-data-quality KB"
version: 0.1.0
cluster: A
cluster_label: "Status & Observation"
side_effect_class: "R0"
owner_crew: "MUMS-C-F-09 DataOps"
owner_agent: "MUMS-A-F-09-08 StorageBudgetReporter"
min_operator_clearance: 1
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-A", "operator-tool"]
---
# `mums-data-quality` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster A
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-F-09`
> Owner agent: `MUMS-A-F-09-08`
> Side-effect class: `R0_read_only`
> Operator clearance: 1+
> Scheduleable: true
> Triggers: chat, slash, cron
> Related skills: mums-status, mums-execution-health
> Fail mode: escalate

## Purpose

Freshness and completeness of every data feed.

## Inputs

- `feed`: `all` | `binance-spot` | `kraken-spot` | `mt5-fx` | `rss-macro`

## Outputs

- last successful ingest timestamp
  - expected vs actual ingest rate
  - missing entries / gaps
  - hash mismatch alerts (corruption)
  - storage used vs budget per feed

## Side effects

none (R0).

## Guardrails

_(see skill sheet)_

## Failure modes

- feed older than expected interval → Level 2
  - corruption detected → Level 3
  - storage budget > 90% → Level 2

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-data-quality <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-data-quality"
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
