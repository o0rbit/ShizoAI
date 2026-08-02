---
slug: mums-risk-veto_kb
title: "mums-risk-veto KB"
version: 0.1.0
cluster: H
cluster_label: "Risk Veto & Blast Radius"
side_effect_class: "R5"
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-07 HermesKillSwitchReceiver"
min_operator_clearance: 3
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-H", "operator-tool"]
---
# `mums-risk-veto` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster H
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-07`
> Side-effect class: `R5_admin_shell_or_system`
> Operator clearance: 3+
> Scheduleable: false
> Triggers: chat, slash
> Related skills: mums-blast-radius, mums-pause-execution,
                 mums-emergency-stop, mums-incident-declare
> Fail mode: critical

## Purpose

Operator override of a RiskPortfolio veto.

## Inputs

- `veto_id`
  - `decision_id`: the blocked decision
  - `co_sign`: literal `"OVERRIDE-VETO"` (operator must type)
  - `reason`: human-readable
  - `incident_id`: optional
  - `size_cap`: optional (downgrade position size)
  - `time_cap`: ISO timestamp (veto override expires)

## Outputs

- override record
  - new effective risk bounds
  - audit chain entry with both RiskPortfolio + ComplianceSecurity

## Side effects

R5 — releases the blocked decision; appends audit.

## Guardrails

- clearance 3 only
  - operator + RiskPortfolio + ComplianceSecurity all cosign
  - override always has size/time cap
  - override expires automatically unless renewed
  - **cannot override a kill-switch** (kill-switch is absolute)

## Failure modes

_(see skill sheet)_

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-risk-veto <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-risk-veto"
  args: { ... }
  context: {agent_id: "<owner_agent>", clearance: 3}
```

The HermesExternalOrchestrator (M-12) routes this request. If
`MUMS-C-M-01 RiskPortfolio, MUMS-C-M-02 ComplianceSecurity` is non-empty, both cosign crews must respond before
execution.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
