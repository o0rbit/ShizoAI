---
slug: mums-resume-execution_kb
title: "mums-resume-execution KB"
version: 0.1.0
cluster: F
cluster_label: "Pause, Kill Switch, Emergency Stop"
side_effect_class: "R5"
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-06 HermesKillSwitchReceiver"
min_operator_clearance: 3
scheduleable: true
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_HERMES_SKILL_SHEETS.md
  - hermes_skill_sheet_kb
tags: ["mums", "hermes-skill", "cluster-F", "operator-tool"]
---
# `mums-resume-execution` KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` Cluster F
> Audience: Hermes operator + MuM's swarm agents
> Owner crew: `MUMS-C-M-12`
> Owner agent: `MUMS-A-M-12-06`
> Side-effect class: `R5_admin_shell_or_system`
> Operator clearance: 3+
> Scheduleable: false
> Triggers: chat, slash
> Related skills: mums-pause-execution, mums-emergency-stop,
                 mums-blast-radius, mums-incident-declare
> Fail mode: critical

## Purpose

Resume R4 (execution) after a pause or stop.

## Inputs

- `co_sign`: literal `"RESUME-RISKED"` (operator must type this)
  - `blast_radius_check`: bool (default true; runs `mums-blast-radius`)
  - `incident_id`: optional (links to incident record)

## Outputs

- blast-radius report
  - resume readiness verdict
  - new risk budget cap (may be reduced)

## Side effects

R5 — flips ExecutionDesk `paused=false`.

## Guardrails

- clearance 3 (highest)
  - requires ExecutionDesk + RiskPortfolio + ComplianceSecurity cosign
  - blast-radius check mandatory by default
  - resume may DOWNGRADE `risk_mode` to `gated-live` (no auto return

## Failure modes

- any cosign crew missing → reject
  - blast-radius RED → reject

## Example

```
(see skill sheet)
```

## How to invoke

From Hermes chat:
```
/mums-resume-execution <args>
```

From a Tier-3 agent request:
```yaml
agent_request:
  skill_id: "mums-resume-execution"
  args: { ... }
  context: {agent_id: "<owner_agent>", clearance: 3}
```

The HermesExternalOrchestrator (M-12) routes this request. If
`MUMS-C-M-06 ExecutionDesk, MUMS-C-M-01 RiskPortfolio,
                        MUMS-C-M-02 ComplianceSecurity` is non-empty, both cosign crews must respond before
execution.

## See also

- `hermes_skill_sheet_kb` — index of all 40 skills
- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheet
- `numerology_mums_kb` — sphere mappings
