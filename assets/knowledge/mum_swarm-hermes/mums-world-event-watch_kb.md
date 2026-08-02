---
slug: mums-world-event-watch_kb
title: "mums-world-event-watch KB"
version: 0.1.0
cluster: K
cluster_label: "External-World Observation"
side_effect_class: "R0_R2"
owner_crew: "MUMS-C-F-02 SentimentIntelligence"
owner_agent: "MUMS-A-F-02-09 CrossSourceSentimentFuser"
min_operator_clearance: 1
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-K", "operator-tool"]
---
# `mums-world-event-watch` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster K
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-F-02`
> Owner agent: `MUMS-A-F-02-09`
> Side-effect class: `R0_read_only, R2_append_only`
> Operator clearance: 1+
> Scheduleable: true
> Triggers: chat, slash, cron, rss_event
> Related skills: mums-market-condition, mums-incident-declare,
                 mums-world-rss-watch
> Fail mode: escalate

## Purpose

Cross-source watch for macro/sentiment/geopolitical shocks.

## Inputs

- `sources`: `gdelt` | `reliefweb` | `aishub` | `fear-greed`

## Outputs

- matched events
  - cross-source corroboration score
  - recommended escalation level

## Side effects

R2.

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
/mums-world-event-watch <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-world-event-watch"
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
