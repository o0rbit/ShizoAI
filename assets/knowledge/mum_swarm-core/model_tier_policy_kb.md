---
slug: model_tier_policy_kb
title: "Model Tier Policy KB"
version: 0.1.0
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-04 HermesPlanTaskLauncher"
update_cadence: "rare"
audience: "initiation-master, operator, swarm-admin"
side_effect_class: "R3"
tags: ["mums", "model-tier", "light-standard-heavy", "cost"]
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_AGENT_ROSTER_PLAN.md
  - MUMS_HERMES_SKILL_SHEETS.md
---
# Model Tier Policy KB

> Source: `MUMS_AGENT_BODY_TEMPLATES.md` §1.2 + §7
> Audience: Initiation Master + Hermes `mums-model-tier` skill + SwarmAdminImporter
> Owner crew: `MUMS-C-M-12 HermesExternalOrchestrator`
> Update cadence: rarely; only on cost/latency policy change

## Purpose

How model tiers (`light` / `standard` / `heavy`) are assigned to the
321 agents. Used by the Initiation Master during bootstrap and by the
operator via `mums-model-tier` for reassignments.

## The three tiers

| Tier      | Cost relative | Latency | Use case                                |
|-----------|---------------|---------|------------------------------------------|
| `light`   | 1×            | <500ms  | Watchers, feed classifiers, simple summaries |
| `standard`| 5-10×         | 1-3s    | Research, evidence synthesis, normal TA |
| `heavy`   | 20-50×        | 3-10s   | Risk veto, final synthesis, multi-source contradiction resolution |

## Default assignment by crew tier

| Crew tier | Default agent tier | Exceptions                              |
|-----------|--------------------|------------------------------------------|
| Tier-1 (Foundation) | `light`     | `standard` for Synthesizer/Curator roles |
| Tier-2 (Coordinator) | `standard` | `heavy` for gatekeepers, ensemble builders |
| Tier-3 (Meta)        | `heavy`    | `standard` for reporters, `light` for heartbeat |

## Specific exceptions

These agents MUST stay on `heavy`:

- C-01-02 ForecastDirector (gatekeeper)
- C-01-03 HeadOfExecution (gatekeeper)
- C-01-14 HandoffToExecutionDesk (owner)
- C-02-11 WalkForwardValidator (heavy validation)
- C-02-12 MonteCarloSimulator (heavy compute)
- C-02-13 ParameterOptimizer (heavy compute)
- C-02-18 ReproducibilityGuard (gatekeeper)
- C-06-01 VaRCalculator (heavy math)
- C-06-12 MonteCarloSimulator (heavy stress)
- C-06-16 RiskBudgetAllocator (heavy)
- M-01-01 CRO (gatekeeper)
- M-01-02 PortfolioRiskStateCurator (heavy)
- M-01-07 KillSwitchOperator (owner)
- M-01-10 CrisisModeActivator (owner)
- M-02-01 CSO (gatekeeper)
- M-02-03 CredentialVaultCustodian (owner)
- M-02-08 AuditChainSigner (owner)
- M-06-01..07 (all execution owners + Hummingbot/MT5/Alpaca/IBKR operators)
- M-08-09 WorkflowPromoterToExecution (gatekeeper)
- M-09-01..05 (all CausalMesh primary agents)
- M-12-03 HermesSkillSheetOwner (owner)
- M-12-04 HermesPlanTaskLauncher (owner)
- M-12-06 HermesKillSwitchReceiver (owner)
- M-12-08 HermesResumeOperator (owner)

These agents MAY be on `light`:

- All `heartbeat` agents (5 across the swarm)
- All `reporter` agents in Tier-3 may be `standard`
- All `worker` agents in Tier-1 default to `light`

## Reassignment rules

The operator can reassign tiers via `mums-model-tier`:

```yaml
mums-model-tier agent_id=<id> target_tier=<light|standard|heavy> reason=<text>
```

### Constraints

- **Heavy tier requires `mums-llm-budget` check first.** Operator cannot
  raise an agent to `heavy` without checking the projected cost.
- **Cannot raise more than 5 agents to `heavy` per day without clearance 2.**
- **All R4 + R5 agents must stay on `heavy`.** Validator enforces.
- **Cannot lower an owner/gatekeeper/veto_cosigner agent below `standard`.**
- **Heartbeat agents must stay on `light`.** They don't need more.

### Tier downgrade protocol

To downgrade a heavy agent (e.g. cost-cutting):

1. Operator issues `mums-model-tier target_tier=standard`.
2. The system checks: is this agent currently an owner/gatekeeper/
   veto_cosigner? If yes, reject.
3. If no, the change is queued for off-peak hours (next 22:00-07:00).
4. The agent's task scheduler receives the new tier.
5. Audit entry written with reason.

## Cost projection

Default cost per agent per day (estimates, not contractual):

| Tier     | Cost per agent per day | Notes                           |
|----------|------------------------|----------------------------------|
| light    | $0.10 - $0.50          | Mostly small models             |
| standard | $1 - $5                | Mid-tier models                  |
| heavy    | $10 - $50              | Frontier models                  |

Aggregate swarm daily cost (321 agents):

- Heavy: 80 agents × $30 avg = $2,400
- Standard: 100 agents × $3 avg = $300
- Light: 141 agents × $0.30 avg = $42
- **Total: ~$2,742/day** at full utilization

This is a planning number; actual cost depends on call frequency.

## See also

- `MUMS_AGENT_BODY_TEMPLATES.md` §1.2 — default model_tier rules
- `numerology_mums_kb` — sphere mappings
- `escalation_policy_kb` — how heavy agents fit the operator persona