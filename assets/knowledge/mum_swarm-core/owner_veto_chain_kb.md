---
slug: owner_veto_chain_kb
title: "Owner / Veto Chain KB"
version: 0.1.0
owner_crew: "MUMS-C-M-02 ComplianceSecurity"
owner_agent: "MUMS-A-M-02-01 CSO"
update_cadence: "rare"
audience: "gatekeepers, R4-owners, kill-switch receivers"
side_effect_class: "R0"
tags: ["mums", "governance", "veto", "r4"]
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_AGENT_ROSTER_PLAN.md
  - MUMS_HERMES_SKILL_SHEETS.md
---
# Owner / Veto Chain KB

> Source: `MUMS_AGENT_ROSTER_PLAN.md` §10, `MUMS_CAPABILITY_BUNDLES.yaml` `approval_chains`
> Audience: every gatekeeper + every R4 owner + Hermes kill-switch receiver
> Owner crew: `MUMS-C-M-02 ComplianceSecurity`
> Update cadence: only on roster reshape or bundle policy change

## Purpose

Single source of truth for "who vetoes what, who signs what". This KB is
referenced by every agent that emits a Trade Intent, every agent that
produces a veto, and every kill-switch receiver. If the chain is wrong,
no R4 action may execute.

## The chain (canonical)

```
Trade Intent
    │
    ▼
ForecastDirector (C-01-02, gatekeeper, heavy)
    │  approves forecast aggregation
    ▼
HeadOfExecution (C-01-03, gatekeeper, heavy)
    │  receives intent, applies co-sign
    ▼
HandoffToExecutionDesk (C-01-14, owner, heavy)
    │  assembles handoff package
    ▼
CRO (M-01-01, gatekeeper, heavy)  ─────┐
    │  risk veto                       │  both must PASS
    ▼                                   │  before R4 may run
CSO (M-02-01, gatekeeper, heavy)  ─────┘
    │  compliance + security veto
    ▼
HeadOfExecution (M-06-01, gatekeeper, heavy)
    │  final live-execution gate
    ▼
LiveOrderRouter (M-06-02, owner, heavy)
    │  routes to broker / hummingbot / mt5 / paper
    ▼
BrokerOrderOperator / HummingbotOperator / MT5OrderOperator
    │  executes the R4 call
    ▼
PostTradeReporter (C-01-15 or M-06-10, reporter)
    │  attribution
    ▼
JournalAudit crew (M-04) appends to audit chain
```

## Veto co-sign matrix

| Decision                         | Required co-signers                       |
|----------------------------------|-------------------------------------------|
| Trade Intent (entry)             | M-01 CRO + M-02 CSO + M-06 HeadOfExecution |
| Trade Intent (exit / close)      | M-01 CRO + M-02 CSO                       |
| Trade Intent (paper-only)        | M-04 JournalAudit (auto, no veto)         |
| Strategy promotion paper → live  | M-07 PaperStrategyPromoter + M-01 + M-02 |
| Strategy demotion live → paper   | M-07 PaperStrategyDemoter + M-01 + M-02  |
| Roster add / remove agent        | M-12 HermesExternalOrchestrator + M-02   |
| Cross-crew activation add        | M-01 + M-02                               |
| Schedule (R4-touching)           | M-01                                      |
| Bootstrap import                 | M-02 + M-04                               |
| Kill-switch engage               | Operator (Hermes) + auto-audit            |
| Kill-switch disengage            | Operator + M-06 + M-01 + M-02 (clearance 3) |
| Risk-veto override               | Operator + M-01 + M-02 (clearance 3)      |

## Hard rules

- **No single owner can self-sign.** R4 actions require both M-01 and M-02.
- **M-06 HeadOfExecution is the last gate**, not a co-signer of intent.
- **Kill-switch is absolute.** No operator override can engage R4 after
  kill-switch fires; only `mums-emergency-stop` can disengage.
- **Veto is non-overridable for circuit-breaker events.** Auto-pause on
  drawdown > 18% or VaR breach > 2× is enforced by Akel/Tradeus, not veto-able.
- **Veto override always expires.** `time_cap` ISO timestamp required.

## When to consult this KB

- Before producing any trade-intent handoff.
- Before any roster change.
- Before any risk-veto override.
- During incident response to verify the chain is intact.
- After any audit-chain integrity break.

## See also

- `kill_switch_protocol_kb` — engagement / disengagement protocol
- `risk_limits_kill_switch_kb` (Helge v1) — numeric limits
- `MUMS_AGENT_ROSTER_PLAN.md` §10 — escalation ladder