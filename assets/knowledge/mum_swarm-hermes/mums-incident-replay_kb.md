---
slug: mums-incident-replay_kb
title: "mums-incident-replay KB"
version: 0.1.0
cluster: G
cluster_label: "Audit, Replay, Trace"
side_effect_class: "R0"
owner_crew: "MUMS-C-M-04 JournalAudit"
owner_agent: "MUMS-A-M-04-02 AuditChainSigner"
min_operator_clearance: 1
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-G", "operator-tool"]
---
# `mums-incident-replay` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster G
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-04`
> Owner agent: `MUMS-A-M-04-02`
> Side-effect class: `R0_read_only`
> Operator clearance: 1+
> Scheduleable: true
> Triggers: chat, slash, cron
> Related skills: mums-incident-declare, mums-incident-close,
                 mums-replay-session, mums-trace
> Fail mode: continue

## Purpose

Walk through every decision/action during an incident.

## Inputs

- `incident_id`
  - `format`: `compact` | `matrix` | `pdf`

## Outputs

- full timeline
  - root-cause hypothesis (LLM-extracted)
  - decision points where veto/escalation was overridden or missed
  - audit-chain integrity check for incident window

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
/mums-incident-replay <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-incident-replay"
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
