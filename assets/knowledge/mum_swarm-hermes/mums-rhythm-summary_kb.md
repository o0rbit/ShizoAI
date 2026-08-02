---
slug: mums-rhythm-summary_kb
title: "mums-rhythm-summary KB"
version: 0.1.0
cluster: E
cluster_label: "Daily / Weekly / Monthly Rhythm"
side_effect_class: "R0"
owner_crew: "MUMS-C-M-11 CockpitComms"
owner_agent: "MUMS-A-M-11-08 DailyBriefingAuthor"
min_operator_clearance: 0
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-E", "operator-tool"]
---
# `mums-rhythm-summary` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster E
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-11`
> Owner agent: `MUMS-A-M-11-08`
> Side-effect class: `R0_read_only`
> Operator clearance: 0+
> Scheduleable: true
> Triggers: chat, slash
> Related skills: mums-daily-digest, mums-weekly-strategy
> Fail mode: continue

## Purpose

Lightweight rhythm overview (when did last digest/weekly/
  postmortem run, when is the next).

## Inputs

_(no inputs)_

## Outputs

_(no outputs)_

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
/mums-rhythm-summary <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-rhythm-summary"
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
