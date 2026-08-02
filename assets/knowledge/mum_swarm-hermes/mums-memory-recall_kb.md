---
slug: mums-memory-recall_kb
title: "mums-memory-recall KB"
version: 0.1.0
cluster: J
cluster_label: "Knowledge & Memory"
side_effect_class: "R0"
owner_crew: "MUMS-C-M-05 MemoryCartographer"
owner_agent: "MUMS-A-M-05-06 MarkdownVaultCurator"
min_operator_clearance: 0
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-J", "operator-tool"]
---
# `mums-memory-recall` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster J
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-05`
> Owner agent: `MUMS-A-M-05-06`
> Side-effect class: `R0_read_only`
> Operator clearance: 0+
> Scheduleable: true
> Triggers: chat, slash, cron
> Related skills: mums-knowledge-sync, mums-trace
> Fail mode: continue

## Purpose

Recall from Spherion/Elastic/Postgres/MinIO across all
  memory corpora.

## Inputs

- `query`
  - `corpus`: `spherion` | `elastic` | `minio` | `postgres` | `all`
  - `mode`: `keyword` | `semantic` | `hybrid`
  - `top_k`: default 10
  - `filter`: optional agent_id / crew_id / time range

## Outputs

- ranked hits with provenance (source URL, timestamp, hash)
  - bubble graph links (Spherion)

## Side effects

_(see skill sheet)_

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
/mums-memory-recall <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-memory-recall"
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
