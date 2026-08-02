---
slug: mums-xcrew-add_kb
title: "mums-xcrew-add KB"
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
# `mums-xcrew-add` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster B
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-04`
> Side-effect class: `R3_state_write`
> Operator clearance: 2+
> Scheduleable: false
> Triggers: chat, slash
> Related skills: mums-xcrew-list, mums-xcrew-remove, mums-blast-radius
> Fail mode: abort

## Purpose

Add a cross-crew activation to an agent.

## Inputs

- `agent_id`
  - `target_crew_id`
  - `priority`: `1..3`
  - `reason`: human-readable justification
  - `expires_at`: ISO timestamp (optional)

## Outputs

- new activation ID
  - updated effective capability set
  - pre-flight risk veto result

## Side effects

R3 — modifies agent's `meta.xcrews` via
  `bubble_update` (Spherion) + audit append.

## Guardrails

- max 3 secondary activations per agent (validator enforces)
  - no R4/R5 promotion via `consumer` crew (validator enforces)
  - requires cosign from M-01 + M-02 before apply
  - dry-run by default; `apply=true` required to commit

## Failure modes

- would exceed 3 activations → reject
  - would promote R3→R4 implicitly → reject
  - cosign denied → reject

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-xcrew-add <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-xcrew-add"
  args: { ... }
  context: {agent_id: "<owner_agent>", clearance: 2}
```

The HermesExternalOrchestrator (M-12) routes this request. If
`MUMS-C-M-01 RiskPortfolio, MUMS-C-M-02 ComplianceSecurity` is non-empty, both cosign crews must respond before
execution.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
