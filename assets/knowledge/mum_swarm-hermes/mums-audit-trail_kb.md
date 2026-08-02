---
slug: mums-audit-trail_kb
title: "mums-audit-trail KB"
version: 0.1.0
cluster: G
cluster_label: "Audit, Replay, Trace"
side_effect_class: "R0"
owner_crew: "MUMS-C-M-04 JournalAudit"
owner_agent: "MUMS-A-M-04-08 AuditQueryBuilder"
min_operator_clearance: 1
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-G", "operator-tool"]
---
# `mums-audit-trail` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster G
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-04`
> Owner agent: `MUMS-A-M-04-08`
> Side-effect class: `R0_read_only`
> Operator clearance: 1+
> Scheduleable: true
> Triggers: chat, slash, cron
> Related skills: mums-trace, mums-replay-session, mums-incident-replay
> Fail mode: continue

## Purpose

Search/filter/export the audit chain.

## Inputs

- `since`, `until`
  - `actor`: `agent:<id>` | `crew:<id>` | `operator`
  - `side_effect_class`: list
  - `tool`: optional
  - `decision_id`: optional
  - `format`: `compact` | `json` | `csv` | `grafana-deeplink`
  - `export_to`: optional Matrix/Spherion/MinIO path

## Outputs

- matching audit entries
  - summary stats (count by class, by crew)

## Side effects

none (R0); export may write to R2/R3 sink.

## Guardrails

- never exports raw credentials
  - never exports raw `agent_shell` / `hermes_execute` arguments (redacts)
  - audit chain read-only; entries are append-only by design

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-audit-trail <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-audit-trail"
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
