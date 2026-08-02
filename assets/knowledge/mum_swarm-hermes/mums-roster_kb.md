---
slug: mums-roster_kb
title: "mums-roster KB"
version: 0.1.0
cluster: B
cluster_label: "Roster & Crew Management"
side_effect_class: "R0"
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-05 HermesStateInspector"
min_operator_clearance: 0
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-B", "operator-tool"]
---
# `mums-roster` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster B
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-05`
> Side-effect class: `R0_read_only`
> Operator clearance: 0+
> Scheduleable: true
> Triggers: chat, slash, cron
> Related skills: mums-status, mums-xcrew-list, mums-bundle-show
> Fail mode: continue

## Purpose

Show current 27-crew / 321-agent roster.

## Inputs

- `view`: `summary` | `tier-breakdown` | `crew-detail` | `agent-detail`
  - `tier`: `all` | `foundation` | `coordinator` | `meta`
  - `crew_id`: optional filter
  - `bundle`: optional filter

## Outputs

- crew roster (size, bundle, owner agents)
  - agent roster (role, bundles, cross-crew activations, model tier)
  - missing crews / agents vs target
  - invariants check (27/321/963)

## Side effects

none (R0).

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
/mums-roster <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-roster"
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
