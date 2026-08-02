---
slug: mums-llm-budget_kb
title: "mums-llm-budget KB"
version: 0.1.0
cluster: I
cluster_label: "Model Tier & Resource Budget"
side_effect_class: "R0"
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-05 HermesStateInspector"
min_operator_clearance: 0
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-I", "operator-tool"]
---
# `mums-llm-budget` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster I
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-05`
> Side-effect class: `R0_read_only`
> Operator clearance: 0+
> Scheduleable: true
> Triggers: chat, slash, cron
> Related skills: mums-model-tier, mums-storage-budget
> Fail mode: escalate

## Purpose

LLM token + cost report.

## Inputs

- `since`: default 24h
  - `group_by`: `tier` | `agent` | `crew` | `model`

## Outputs

- tokens used / cost / per-agent breakdown
  - burn rate vs budget
  - projected end-of-month cost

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
/mums-llm-budget <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-llm-budget"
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
