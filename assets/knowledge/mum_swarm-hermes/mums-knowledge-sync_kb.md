---
slug: mums-knowledge-sync_kb
title: "mums-knowledge-sync KB"
version: 0.1.0
cluster: J
cluster_label: "Knowledge & Memory"
side_effect_class: "R3"
owner_crew: "MUMS-C-M-05 MemoryCartographer"
owner_agent: "MUMS-A-M-05-01 GalaxyCurator"
min_operator_clearance: 1
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-J", "operator-tool"]
---
# `mums-knowledge-sync` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster J
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-05`
> Owner agent: `MUMS-A-M-05-01`
> Side-effect class: `R3_state_write`
> Operator clearance: 1+
> Scheduleable: true
> Triggers: chat, slash, cron
> Related skills: mums-memory-recall, mums-roster
> Fail mode: escalate

## Purpose

Sync knowledge bases between Helge v1 (`knowledge-new/`)
  and MuM's agent metadata.

## Inputs

- `source`: file path or `all`
  - `target_agents`: optional list (default: all agents referencing KB)
  - `dry_run`: bool (default true)

## Outputs

- sync diff
  - unresolved references (KB not assigned to any agent)
  - KBs with no agents (orphans)

## Side effects

R3 — updates agent knowledge references.

## Guardrails

- dry-run by default
  - cannot delete a KB while ≥ 1 agent references it (warn only)

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-knowledge-sync <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-knowledge-sync"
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
