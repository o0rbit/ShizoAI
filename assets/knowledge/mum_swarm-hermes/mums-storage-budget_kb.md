---
slug: mums-storage-budget_kb
title: "mums-storage-budget KB"
version: 0.1.0
cluster: I
cluster_label: "Model Tier & Resource Budget"
side_effect_class: "R0"
owner_crew: "MUMS-C-F-09 DataOps"
owner_agent: "MUMS-A-F-09-08 StorageBudgetReporter"
min_operator_clearance: 0
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-I", "operator-tool"]
---
# `mums-storage-budget` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster I
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-F-09`
> Owner agent: `MUMS-A-F-09-08`
> Side-effect class: `R0_read_only`
> Operator clearance: 0+
> Scheduleable: true
> Triggers: chat, slash, cron
> Related skills: mums-llm-budget, mums-data-quality
> Fail mode: escalate

## Purpose

Storage budget vs usage across MinIO/Postgres/Elastic/Spherion.

## Inputs

- `scope`: `all` | `minio` | `postgres` | `elasticsearch` | `spherion`

## Outputs

- used GB / budget
  - growth rate
  - top consumers
  - projected exhaustion date
  - cold candidates

## Side effects

_(see skill sheet)_

## Guardrails

_(see skill sheet)_

## Failure modes

- any source > 90% → Level 2

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-storage-budget <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-storage-budget"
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
