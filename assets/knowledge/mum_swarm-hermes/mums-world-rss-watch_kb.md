---
slug: mums-world-rss-watch_kb
title: "mums-world-rss-watch KB"
version: 0.1.0
cluster: A
cluster_label: "Status & Observation"
side_effect_class: "R0_R2"
owner_crew: "MUMS-C-F-07 NewsDesk"
owner_agent: "MUMS-A-F-07-01 RSSHubCurator"
min_operator_clearance: 1
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-A", "operator-tool"]
---
# `mums-world-rss-watch` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster A
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-F-07`
> Owner agent: `MUMS-A-F-07-01`
> Side-effect class: `R0_read_only, R2_append_only`
> Operator clearance: 1+
> Scheduleable: true
> Triggers: chat, slash, cron, rss_event
> Related skills: mums-market-condition, mums-incident-declare
> Fail mode: escalate

## Purpose

Live RSSHub feed watch with alert triggers.

## Inputs

- `sources`: comma-separated feed IDs or `all`
  - `keywords`: alert keywords (any-of / all-of / regex)
  - `severity`: `low` | `medium` | `high` | `critical`
  - `window`: how long to watch (default 24h)

## Outputs

- matching items
  - alert digest
  - suggested escalation level

## Side effects

append to audit chain (R2).

## Guardrails

_(see skill sheet)_

## Failure modes

- critical keyword match → auto-escalate to Level 3
  - feed unreachable → Level 2 if persistent

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-world-rss-watch <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-world-rss-watch"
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
