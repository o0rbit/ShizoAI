---
slug: mums-pause-execution_kb
title: "mums-pause-execution KB"
version: 0.1.0
cluster: F
cluster_label: "Pause, Kill Switch, Emergency Stop"
side_effect_class: "R5"
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-06 HermesKillSwitchReceiver"
min_operator_clearance: 2
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-F", "operator-tool"]
---
# `mums-pause-execution` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster F
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-06`
> Side-effect class: `R5_admin_shell_or_system`
> Operator clearance: 2+
> Scheduleable: false
> Triggers: chat, slash, circuit
> Related skills: mums-resume-execution, mums-emergency-stop,
                 mums-incident-declare, mums-status
> Fail mode: critical

## Purpose

Pause ALL R4 (execution) actions across the swarm.

## Inputs

- `scope`: `all` | `venue:<id>` | `strategy:<id>` | `agent:<id>`
  - `reason`: human-readable (required)
  - `until`: ISO timestamp (optional; default indefinite)
  - `co_sign`: literal `"PAUSE-NOW"` (operator must type this)

## Outputs

- pause record
  - current open positions (per venue)
  - pending orders (per venue)
  - ETA of any in-flight close
  - notification log

## Side effects

R5 — flips ExecutionDesk `paused=true`; emits
  MQTT topic `hermes/cmd/pause`; engages RiskPortfolio kill-switch.

## Guardrails

- hard-coded minimum clearance 2 (no auto-pause by sub-agents)
  - requires operator co-sign phrase
  - cannot be scheduled (operator-only)
  - in-flight orders are NOT cancelled, only new orders are blocked
  - to also cancel open orders, must use `mums-emergency-stop`

## Failure modes

- broker unreachable → continue blocking locally, escalate Level 3
  - R4 was already paused → idempotent, no-op

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-pause-execution <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-pause-execution"
  args: { ... }
  context: {agent_id: "<owner_agent>", clearance: 2}
```

The HermesExternalOrchestrator (M-12) routes this request. If
`MUMS-C-M-06 ExecutionDesk, MUMS-C-M-01 RiskPortfolio` is non-empty, both cosign crews must respond before
execution.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
