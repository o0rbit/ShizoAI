---
slug: mums-fork-crew_kb
title: "mums-fork-crew KB"
version: 0.1.0
cluster: B
cluster_label: "Roster & Crew Management"
side_effect_class: "R3"
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-04 HermesPlanTaskLauncher"
min_operator_clearance: 3
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-B", "operator-tool"]
---
# `mums-fork-crew` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster B
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-04`
> Side-effect class: `R3_state_write`
> Operator clearance: 3+
> Scheduleable: false
> Triggers: chat, slash
> Related skills: mums-xcrew-add, mums-roster, mums-blast-radius
> Fail mode: abort

## Purpose

A/B fork of a crew (e.g. for strategy A/B testing).

## Inputs

- `source_crew_id`
  - `fork_name`
  - `override_bundles`: optional list
  - `override_agents`: optional list

## Outputs

- new crew ID `MUMS-C-<TIER>-<NN>-fork-<name>`
  - diff vs source
  - resource cost estimate
  - sandbox/canary boundary

## Side effects

R3 — creates a new crew + new agents with
  `MUMS-A-...-fork-...` IDs.

## Guardrails

- forks cannot have R4 unless source has R4 AND operator clears Level 3
  - max 3 concurrent forks per crew
  - auto-expires after 30 days unless promoted or killed

## Failure modes

- would exceed roster target → reject
  - resource cost > 2× source → escalate

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-fork-crew <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-fork-crew"
  args: { ... }
  context: {agent_id: "<owner_agent>", clearance: 3}
```

The HermesExternalOrchestrator (M-12) routes this request. If
`MUMS-C-M-01 RiskPortfolio, MUMS-C-M-02 ComplianceSecurity` is non-empty, both cosign crews must respond before
execution.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
