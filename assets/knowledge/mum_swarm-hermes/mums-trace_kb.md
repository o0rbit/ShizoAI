---
slug: mums-trace_kb
title: "mums-trace KB"
version: 0.1.0
cluster: A
cluster_label: "Status & Observation"
side_effect_class: "R0"
owner_crew: "MUMS-C-M-11 CockpitComms"
owner_agent: "MUMS-A-M-11-04 ReportDigestBuilder"
min_operator_clearance: 1
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-A", "operator-tool"]
---
# `mums-trace` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster A
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-11`
> Owner agent: `MUMS-A-M-11-04`
> Side-effect class: `R0_read_only`
> Operator clearance: 1+
> Scheduleable: true
> Triggers: chat, slash, cron
> Related skills: mums-status, mums-replay-session, mums-audit-trail
> Fail mode: continue

## Purpose

Trace a single decision through the swarm.

## Inputs

- `decision_id` (from audit chain)
  - `depth`: `summary` | `agents` | `tools` | `full`
  - `format`: `compact` | `matrix` | `spherion-bubble`

## Outputs

- decision timeline (timestamped crew → agent → tool chain)
  - every tool called, with bundle, side-effect class, owner
  - every input/output (truncated)
  - co-sign records from RiskPortfolio + ComplianceSecurity
  - approval status, veto status
  - rejection reason if vetoed

## Side effects

none (R0).

## Guardrails

- never includes raw credentials
  - never includes `agent_shell`/`hermes_execute` arguments (redacts)
  - max trace window: 7 days

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-trace <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-trace"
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
