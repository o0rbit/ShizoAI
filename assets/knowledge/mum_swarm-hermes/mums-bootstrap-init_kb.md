---
slug: mums-bootstrap-init_kb
title: "mums-bootstrap-init KB"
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
# `mums-bootstrap-init` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster D
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-04`
> Side-effect class: `R3_state_write`
> Operator clearance: 3+
> Scheduleable: true
> Triggers: chat, slash
> Related skills: mums-bootstrap-validate, mums-bootstrap-migrate,
                 mums-status, mums-emergency-stop
> Fail mode: critical

## Purpose

Invoke `mums_initiation_kickoff` to bootstrap the 27-crew /
  321-agent swarm from approved templates.

## Inputs

- `task_prompt`: human-readable intent
  - `template_set`: `mums-v0.1-megalodon` (default)
  - `default_llm`: fallback model
  - `model_tiers`: `{ light, standard, heavy }`
  - `enabled_mcp_servers`: list (must include all 8 trading-mcp servers

## Outputs

- import diff (created/updated/skipped)
  - missing MCP servers/tools
  - model allocation summary
  - schedule summary
  - denied high-risk capability requests
  - next required human action

## Side effects

R3 — creates/updates agents, crews, schedules.
  Triggers `MUMS_BOOTSTRAP_VALIDATION` task on success.

## Guardrails

- dry-run by default; `apply=true` required to commit
  - ComplianceSecurity cosign required
  - missing MCP server → mark affected crews blocked, never silent
  - cannot run while R4 is live (`gated-live`) unless explicit operator

## Failure modes

- missing server critical → critical fail, abort import
  - missing server optional → degrade, continue with warning
  - roster invariant violation → reject import

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-bootstrap-init <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-bootstrap-init"
  args: { ... }
  context: {agent_id: "<owner_agent>", clearance: 3}
```

The HermesExternalOrchestrator (M-12) routes this request. If
`MUMS-C-M-02 ComplianceSecurity` is non-empty, both cosign crews must respond before
execution.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
