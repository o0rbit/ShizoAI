---
slug: mums-bootstrap-migrate_kb
title: "mums-bootstrap-migrate KB"
version: 0.1.0
cluster: D
cluster_label: "Bootstrap, Validation, Migration"
side_effect_class: "R3"
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-04 HermesPlanTaskLauncher"
min_operator_clearance: 3
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-D", "operator-tool"]
---
# `mums-bootstrap-migrate` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster D
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-04`
> Side-effect class: `R3_state_write`
> Operator clearance: 3+
> Scheduleable: false
> Triggers: chat, slash
> Related skills: mums-bootstrap-init, mums-bootstrap-validate,
                 mums-xcrew-add, mums-roster
> Fail mode: critical

## Purpose

Migrate from Helge v1 (11 crews / 53 agents) to MuM's
  roster (27 crews / 321 agents).

## Inputs

- `source_dir`: `addons/agent/shizoai/assets/crews-new/`
  - `target_set`: `mums-v0.1-megalodon`
  - `dry_run`: bool (default true)
  - `apply`: bool (must be true)
  - `keep_v1`: bool (default false; if true, v1 stays alongside)

## Outputs

- mapping table (v1 crew → MuM's anchor crew)
  - promoted agent count
  - newly created agent count
  - knowledge base wiring report
  - cross-crew activation proposal

## Side effects

R3 — creates/updates agents/crews per migration plan.

## Guardrails

- dry-run by default
  - requires ComplianceSecurity + JournalAudit cosign
  - cannot run if R4 is live
  - post-migration: kick off `MUMS_BOOTSTRAP_VALIDATION`

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-bootstrap-migrate <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-bootstrap-migrate"
  args: { ... }
  context: {agent_id: "<owner_agent>", clearance: 3}
```

The HermesExternalOrchestrator (M-12) routes this request. If
`MUMS-C-M-02 ComplianceSecurity, MUMS-C-M-04 JournalAudit` is non-empty, both cosign crews must respond before
execution.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
