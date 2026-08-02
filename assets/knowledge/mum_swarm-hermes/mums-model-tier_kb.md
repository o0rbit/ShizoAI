---
slug: mums-model-tier_kb
title: "mums-model-tier KB"
version: 0.1.0
cluster: I
cluster_label: "Model Tier & Resource Budget"
side_effect_class: "R3"
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-04 HermesPlanTaskLauncher"
min_operator_clearance: 1
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-I", "operator-tool"]
---
# `mums-model-tier` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster I
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-04`
> Side-effect class: `R3_state_write`
> Operator clearance: 1+
> Scheduleable: false
> Triggers: chat, slash
> Related skills: mums-roster, mums-blast-radius, mums-llm-budget
> Fail mode: abort

## Purpose

Reassign model tier (`light`/`standard`/`heavy`) per agent.

## Inputs

- `agent_id` | `crew_id` | `bundle_id`
  - `target_tier`: `light` | `standard` | `heavy`
  - `reason`

## Outputs

- updated tier map
  - estimated cost change
  - estimated latency change

## Side effects

R3 — writes tier to agent metadata.

## Guardrails

- heavy tier requires `mums-llm-budget` check first
  - cannot raise more than 5 agents to `heavy` per day without clearance 2
  - all R4 + R5 agents must stay on `heavy` (validator enforces)

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-model-tier <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-model-tier"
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
