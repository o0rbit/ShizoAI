---
slug: mums-emergency-stop_kb
title: "mums-emergency-stop KB"
version: 0.1.0
cluster: F
cluster_label: "Pause, Kill Switch, Emergency Stop"
side_effect_class: "R5"
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-06 HermesKillSwitchReceiver"
min_operator_clearance: 3
scheduleable: false
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
  - kill_switch_protocol_kb
tags: ["mums", "hermes-skill", "cluster-F", "operator-tool", "kill-switch", "MUM-STOP"]
---

# `mums-emergency-stop` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster F
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-06`
> Side-effect class: `R5`
> Operator clearance: 3+
> Scheduleable: false
> Triggers: chat, slash, circuit
> Related skills: mums-pause-execution, mums-incident-declare, mums-status, mums-resume-execution
> Fail mode: critical

## Purpose

Full kill switch — cancel all open orders, flatten positions (or
reduce-only), block new R4, declare incident.

## Inputs

- `co_sign`: literal `"MUM-STOP"` (or operator-configured keyword)
- `flatten`: `cancel-orders-only` | `reduce-only` | `flat-now`
- `venue`: `all` | `<id>`
- `incident_id`: optional
- `quiet`: bool (default false; if true, suppress non-critical alerts)

## Outputs

- kill-switch engaged timestamp
- cancel results per venue
- flatten results per venue (if requested)
- incident declaration
- estimated recovery time
- audit chain entry with all decisions

## Side effects

R5 — engages global kill-switch; cancels open orders via broker;
emits MQTT `hermes/cmd/killswitch`; auto-declares incident if not
already declared.

## Guardrails

- **highest-priority skill in the swarm**
- operator-only, no swarm cosign required
- co-sign keyword required (no accidental trigger)
- silent during `quiet_hours` only if `quiet=true`
- cannot be scheduled (operator must type the keyword)
- works even when swarm is partially degraded

## Failure modes

- broker unreachable → emit MQTT emergency to broker,
  attempt cancel via MQ fallback; escalate Level 5
- cancel partial → keep kill-switch engaged; escalate Level 5
- audit chain write fails → keep kill-switch engaged, retry async

## Example

```
/mums-emergency-stop co_sign="MUM-STOP" flatten=flat-now venue=all
```

## How to invoke

From Hermes chat:
```
/mums-emergency-stop co_sign="MUM-STOP" flatten=<mode> venue=<scope>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-emergency-stop"
  args: {{ co_sign: "MUM-STOP", flatten: "flat-now", venue: "all" }}
  context: {{agent_id: "MUMS-A-M-12-06", clearance: 3}}
```

The HermesExternalOrchestrator (M-12) routes this request. R5
skills require the operator co-sign keyword even if requested by the
swarm — the swarm can REQUEST, but only the operator can EXECUTE.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `kill_switch_protocol_kb` — full engagement protocol
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
- `escalation_policy_kb` — Level 5 routing