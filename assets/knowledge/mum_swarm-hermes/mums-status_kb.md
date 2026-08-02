---
slug: mums-status_kb
title: "mums-status KB"
version: 0.1.0
cluster: A
cluster_label: "Status & Observation"
side_effect_class: "R0"
owner_crew: "MUMS-C-M-11 CockpitComms"
owner_agent: "MUMS-A-M-11-01 HeartbeatOperator"
min_operator_clearance: 0
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-A", "operator-tool"]
---
# `mums-status` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster A
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-11`
> Owner agent: `MUMS-A-M-11-01`
> Side-effect class: `R0_read_only`
> Operator clearance: 0+
> Scheduleable: true
> Triggers: chat, slash, cron
> Related skills: mums-roster, mums-trace, mums-execution-health,
                 mums-data-quality, mums-market-condition
> Fail mode: continue

## Purpose

One-shot read-only snapshot of swarm health.

## Inputs

- `scope`: `swarm` | `crew:<id>` | `agent:<id>` | `bundle:<id>`
  - `since`: ISO timestamp (default: now-1h)
  - `format`: `compact` | `json` | `matrix` | `grafana-deeplink`

## Outputs

- swarm alive flag (last heartbeat)
  - missing MCP servers/tools
  - active R4 (execution) calls in last `since`
  - active kill-switch flag
  - circuit breaker state
  - per-crew liveness matrix
  - per-agent last-task timestamp
  - data freshness snapshot
  - next scheduled run summary

## Side effects

none (R0).

## Guardrails

- never logs raw tool arguments
  - never reveals credentials
  - truncates large lists at 100 entries

## Failure modes

- MCP server unreachable → mark as `unreachable`, continue
  - timeout → return partial snapshot with explicit `truncated:true`
  - heartbeat older than 60s → escalate to Level 2

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-status <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-status"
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
