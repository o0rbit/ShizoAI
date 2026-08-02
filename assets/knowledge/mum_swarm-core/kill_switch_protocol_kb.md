---
slug: kill_switch_protocol_kb
title: "Kill-Switch Protocol KB"
version: 0.1.0
owner_crew: "MUMS-C-M-01 RiskPortfolio"
owner_agent: "MUMS-A-M-01-07 KillSwitchOperator"
update_cadence: "after-incident"
audience: "operator, kill-switch operators, tier-3"
side_effect_class: "R5"
tags: ["mums", "kill-switch", "emergency", "MUM-STOP"]
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_AGENT_ROSTER_PLAN.md
  - MUMS_HERMES_SKILL_SHEETS.md
---
# Kill-Switch Protocol KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` §F-03 + `MUMS_AGENT_ROSTER_PLAN.md` §11.16
> Audience: Hermes operator + M-01 KillSwitchOperator + M-06 HeadOfExecution + M-12 HermesKillSwitchReceiver
> Owner crew: `MUMS-C-M-01 RiskPortfolio` + `MUMS-C-M-12 HermesExternalOrchestrator`
> Update cadence: after every incident (postmortem)

## Purpose

The kill-switch is the highest-priority skill in the swarm. This KB
documents the exact engagement / disengagement protocol. If you are
about to engage it, read this KB first. If you are about to disengage
it, read this KB twice.

## When to engage

Engage the kill-switch immediately when:

- **Broker API timeout > 60s** AND multiple venues affected
- **Audit chain integrity break detected**
- **Drawdown > 18% in any strategy**
- **VaR breach > 2× baseline**
- **Stablecoin depeg > 100bp**
- **Critical RSS keyword match** (war, exchange hack, regulatory ban)
- **Manual operator decision** (anytime the operator types the keyword)

## How to engage

### Operator path (manual, highest priority)

```
type:  /mums-emergency-stop co_sign="MUM-STOP" flatten=<mode> venue=<scope>
```

The `MUM-STOP` keyword is required. The skill accepts three `flatten` modes:

| Mode               | Behavior                                              |
|--------------------|-------------------------------------------------------|
| `cancel-orders-only`| Cancel open orders, no position changes             |
| `reduce-only`       | Cancel + close all positions via reduce-only orders  |
| `flat-now`          | Cancel + market-close all positions (default for severe incidents) |

### Auto-engage path (swarm)

The kill-switch auto-engages when:

- **Level 5 escalation** fires from `escalation_policy_kb`
- **Circuit breaker** (tradeus) trips
- **Drawdown watchdog** (M-01-04) sees > 18% within 1h window
- **Risk veto** on a critical decision blocks all exits

Auto-engage bypasses the operator co-sign keyword because the swarm has
already determined that delay would cause harm.

## What the kill-switch does

1. **Flips ExecutionDesk `killed=true`** — no new R4 calls accepted.
2. **Emits MQTT `hermes/cmd/killswitch`** — broker cancel attempt.
3. **Cancels open orders** per flatten mode.
4. **Auto-declares incident** if not already declared.
5. **Engages AuditChainSigner** to write the kill event.
6. **Notifies all Tier-3 crews** via Matrix high-priority room.
7. **Engages RiskPortfolio crisis mode** (M-01-10 CrisisModeActivator).

## What the kill-switch does NOT do

- ❌ Does NOT modify static state (no roster changes).
- ❌ Does NOT engage other R4 tools — only blocks them.
- ❌ Does NOT delete audit chain.
- ❌ Does NOT bypass the operator on disengage.

## How to disengage

After the operator has assessed the situation:

```
type:  /mums-resume-execution co_sign="RESUME-RISKED" incident_id=<id>
```

The `RESUME-RISKED` keyword is required. Disengage requires:

- Operator co-sign keyword
- Blast-radius check (`mums-blast-radius` runs automatically)
- Cosign from M-06 + M-01 + M-02 (clearance 3)

The blast-radius check may DOWNGRADE `risk_mode` to `gated-live` —
this is intentional and the operator must explicitly override to return
to fully live.

## What the kill-switch receiver does

The `M-01-07 KillSwitchOperator` and `M-12-06 HermesKillSwitchReceiver`
agents own the kill-switch mechanics:

```yaml
- receive_kill_signal    # listen for operator keyword OR auto-engage
- engage_kill_switch     # flip ExecutionDesk killed=true, emit MQTT
- log_to_audit           # append to immutable audit chain
```

## Failure modes

| Failure                          | Detection                  | Recovery                              |
|----------------------------------|----------------------------|---------------------------------------|
| Broker unreachable              | MQTT fallback              | Local block holds; manual close needed |
| Cancel partial                  | post-cancel reconcile      | Keep killed; escalate Level 5         |
| Audit chain write fails         | retry async                | Keep killed; log to Postgres fallback  |
| Operator forgets keyword        | `MUM-STOP` is mandatory     | No accidental trigger possible        |
| Auto-engage + broker OK         | broker cancel succeeds     | Standard kill protocol                |
| Auto-engage + broker DOWN       | broker cancel fails        | Local block + escalate to Hermes      |

## Recovery plan template

After kill-switch, the operator should run:

1. `mums-incident-replay <incident_id>` — replay the timeline.
2. `mums-audit-trail actor=operator side_effect_class=R5 since=<kill_time>`
   — review all actions during the kill.
3. `mums-blast-radius proposed_action=resume_execution` — check readiness.
4. `mums-status format=matrix` — confirm swarm is ready to resume.
5. `mums-resume-execution co_sign="RESUME-RISKED"` — disengage.

## See also

- `owner_veto_chain_kb` — who can veto vs who can engage
- `escalation_policy_kb` — Level 5 routing
- `audit_redaction_kb` — what gets redacted in audit chain