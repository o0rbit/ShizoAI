---
slug: mums-xcrew-remove_kb
title: "mums-xcrew-remove KB"
version: 0.1.0
cluster: B
cluster_label: "Roster & Crew Management"
side_effect_class: "R3"
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-04 HermesPlanTaskLauncher"
min_operator_clearance: 2
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-B", "operator-tool"]
---
# `mums-xcrew-remove` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster B
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-04`
> Side-effect class: `R3_state_write`
> Operator clearance: 2+
> Scheduleable: false
> Triggers: chat, slash
> Related skills: mums-xcrew-list, mums-xcrew-add
> Fail mode: abort

## Purpose

Remove a cross-crew activation from an agent.

## Inputs

- `agent_id`
  - `target_crew_id`

## Outputs

- removed activation ID
  - effective capability set after removal
  - audit chain update

## Side effects

R3.

## Guardrails

- cannot remove the only remaining activation (agent must have ≥ 1 crew)
  - cannot remove primary crew via this skill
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
/mums-xcrew-remove <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-xcrew-remove"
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
