---
slug: mums-incident-declare_kb
title: "mums-incident-declare KB"
version: 0.1.0
cluster: F
cluster_label: "Pause, Kill Switch, Emergency Stop"
side_effect_class: "R3"
owner_crew: "MUMS-C-M-11 CockpitComms"
owner_agent: "MUMS-A-M-11-07 IncidentCommsLead"
min_operator_clearance: 1
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-F", "operator-tool"]
---
# `mums-incident-declare` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster F
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-11`
> Owner agent: `MUMS-A-M-11-07`
> Side-effect class: `R3_state_write`
> Operator clearance: 1+
> Scheduleable: false
> Triggers: chat, slash, event, circuit
> Related skills: mums-emergency-stop, mums-incident-replay,
                 mums-incident-close, mums-trace
> Fail mode: escalate

## Purpose

Declare an incident, attach trace, gather responders.

## Inputs

- `severity`: `sev1` | `sev2` | `sev3` | `sev4`
  - `title`
  - `description`
  - `affected_crews`: list
  - `affected_strategies`: list
  - `link_decision_ids`: optional list
  - `auto_engaged_killswitch`: bool (default false)

## Outputs

- incident ID
  - Matrix room auto-created
  - Spherion galaxy link
  - responder assignment
  - escalation level applied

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
/mums-incident-declare <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-incident-declare"
  args: { ... }
  context: {agent_id: "<owner_agent>", clearance: 1}
```

The HermesExternalOrchestrator (M-12) routes this request. If
`MUMS-C-M-04 JournalAudit` is non-empty, both cosign crews must respond before
execution.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
