---
slug: mums-bundle-show_kb
title: "mums-bundle-show KB"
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
# `mums-bundle-show` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster B
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-05`
> Side-effect class: `R0_read_only`
> Operator clearance: 0+
> Scheduleable: true
> Triggers: chat, slash, cron
> Related skills: mums-roster, mums-bundle-resolve
> Fail mode: continue

## Purpose

Show a capability bundle's full definition.

## Inputs

- `bundle_id`: `B00`..`B11`
  - `include_tools`: bool (default false)

## Outputs

- bundle metadata (sphere, plane, label, side-effect class)
  - tool_sources (MCP servers + allow/deny)
  - owner crews
  - consumer crews
  - handoff targets
  - if `include_tools`: list of MCP tool names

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
/mums-bundle-show <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-bundle-show"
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
