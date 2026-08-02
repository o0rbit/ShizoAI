---
slug: mums-daily-digest_kb
title: "mums-daily-digest KB"
version: 0.1.0
cluster: E
cluster_label: "Daily / Weekly / Monthly Rhythm"
side_effect_class: "R0_R2"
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
# `mums-daily-digest` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster E
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-11`
> Owner agent: `MUMS-A-M-11-08`
> Side-effect class: `R0_read_only, R2_append_only`
> Operator clearance: 0+
> Scheduleable: true
> Triggers: cron, time_window
> Related skills: mums-status, mums-execution-health, mums-market-condition,
                 mums-data-quality, mums-rhythm-summary
> Fail mode: escalate

## Purpose

Morning brief — single daily report for the operator.

## Inputs

- `scope`: `swarm` | `crew:<id>` | `agent:<id>`
  - `since`: default `now-24h`
  - `format`: `matrix` | `markdown` | `spherion-bubble`
  - `send_to`: Matrix room ID(s)

## Outputs

_(no outputs)_

## Side effects

R2 — appends digest to audit chain + Spherion.

## Guardrails

- default cron: `30 8 * * 1-5` Europe/Berlin
  - persona-aware schedule (Quiet/Active/Crisis)
  - never includes raw credentials
  - never includes raw `agent_shell` / `hermes_execute` arguments

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-daily-digest <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-daily-digest"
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
