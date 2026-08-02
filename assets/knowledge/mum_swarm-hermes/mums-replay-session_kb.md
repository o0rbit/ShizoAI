---
slug: mums-replay-session_kb
title: "mums-replay-session KB"
version: 0.1.0
cluster: G
cluster_label: "Audit, Replay, Trace"
side_effect_class: "R3"
owner_crew: "MUMS-C-M-04 JournalAudit"
owner_agent: "MUMS-A-M-04-02 AuditChainSigner"
min_operator_clearance: 2
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-G", "operator-tool"]
---
# `mums-replay-session` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster G
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-04`
> Owner agent: `MUMS-A-M-04-02`
> Side-effect class: `R3_state_write`
> Operator clearance: 2+
> Scheduleable: false
> Triggers: chat, slash
> Related skills: mums-trace, mums-audit-trail, mums-incident-replay,
                 mums-fork-crew
> Fail mode: abort

## Purpose

Replay a previous decision in a sandbox crew.

## Inputs

- `decision_id`
  - `sandbox_crew`: fork target (default: `M-08 StrategyLab`)
  - `inputs_overrides`: optional (for what-if)
  - `dry_run`: bool (default true)

## Outputs

- replay timeline
  - delta vs original decision
  - if inputs_overrides provided: counterfactual outcome

## Side effects

R3 — creates a replay record in Spherion + audit.

## Guardrails

- never affects live state
  - sandbox-only; no R4 calls
  - requires cosign from M-01 + M-02

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-replay-session <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-replay-session"
  args: { ... }
  context: {agent_id: "<owner_agent>", clearance: 2}
```

The HermesExternalOrchestrator (M-12) routes this request. If
`MUMS-C-M-01 RiskPortfolio, MUMS-C-M-02 ComplianceSecurity` is non-empty, both cosign crews must respond before
execution.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
