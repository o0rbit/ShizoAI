---
slug: operator_discipline_kb
title: "Operator Discipline KB"
version: 0.1.0
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-05 HermesStateInspector"
update_cadence: "monthly"
audience: "operator, cockpit, hermes-external"
side_effect_class: "R0"
tags: ["mums", "operator", "personas", "discipline"]
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_AGENT_ROSTER_PLAN.md
  - MUMS_HERMES_SKILL_SHEETS.md
---
# Operator Discipline KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` §1, §6
> Audience: Hermes operator + CockpitComms + HermesExternalOrchestrator
> Owner crew: `MUMS-C-M-12 HermesExternalOrchestrator`
> Update cadence: monthly review

## Purpose

This KB is the operator's "do not micromanage" contract. It defines what
the operator should and should not do, when to read which digest, and
how to stay out of the swarm's way.

## The "do not micromanage" contract

The operator SHOULD default to:

- **Morning brief only** — read `mums-daily-digest` once after market open.
- **Weekly strategy review** — run `mums-weekly-strategy` once a week.
- **Monthly postmortem** — run `mums-monthly-postmortem` once a month.
- **On escalation only** — react when `mums-escalation-policy` produces a
  Level 2/3 alert.

The operator SHOULD NOT default to:

- Polling `mums-status` more than 4×/day.
- Running `mums-trace` for individual trades.
- Asking the swarm for trade ideas.

If the operator finds themselves doing any of the "SHOULD NOT" actions
more than twice a week, `mums-quiet-hours` and `mums-escalation-policy`
need to be retuned.

## Decision boundaries

| Decision type                          | Who decides                  |
|----------------------------------------|------------------------------|
| Per-trade entry/exit                   | MuM's swarm (Tier-3 gatekeepers) |
| Strategy enable/disable (paper)        | MuM's swarm (C-04 StrategyBacktest) |
| Strategy promote to live               | Operator + RiskPortfolio veto |
| Risk budget allocation                 | MuM's swarm (M-01 RiskPortfolio) |
| Risk budget override                   | Operator + ComplianceSecurity co-sign |
| Roster changes (add/remove agent)      | Operator + SwarmAdminImporter |
| Crew re-shaping                        | Operator + SwarmAdminImporter |
| Schedule changes                       | Operator via `mums-schedule`  |
| Kill switch                            | Operator only (Hermes)        |
| Emergency stop without operator        | Swarm auto via circuit breaker |
| External world event response          | MuM's swarm + escalation      |
| Model tier reassignment                | Operator via `mums-model-tier`|
| Knowledge base sync                    | MuM's swarm (M-05 MemoryCartographer) + Operator approval |

## The three personas

### Quiet Operator (default)

```yaml
persona: quiet
digest_schedule: "08:30 Europe/Berlin, weekdays"
weekly_review: "saturday 10:00 Europe/Berlin"
monthly_postmortem: "first sunday of month"
escalation_max_quiet: 2
escalation_max_active: 3
auto_pause_at_level: 4
kill_switch_at_level: 5
```

### Active Operator

```yaml
persona: active
digest_schedule: "08:30, 12:30, 17:30 Europe/Berlin, weekdays"
weekly_review: "saturday 10:00 Europe/Berlin"
monthly_postmortem: "first sunday of month"
escalation_max_quiet: 3
escalation_max_active: 4
auto_pause_at_level: 4
kill_switch_at_level: 5
```

### Crisis Manager

```yaml
persona: crisis
digest_schedule: "every 30 minutes during market hours"
weekly_review: "saturday 10:00 Europe/Berlin"
monthly_postmortem: "first sunday of month"
escalation_max_quiet: 4
escalation_max_active: 5
auto_pause_at_level: 3
kill_switch_at_level: 4
```

## Anti-patterns

- ❌ Polling the swarm more than 4×/day.
- ❌ Asking for trade ideas.
- ❌ Approving roster changes without blast-radius check.
- ❌ Reading audit logs in real-time (use `mums-audit-trail` with summary).
- ❌ Micromanaging Tier-1 agents (they should run autonomously).
- ❌ Skipping the weekly review.

## See also

- `escalation_policy_kb` — Level 0..5 routing
- `kill_switch_protocol_kb` — when to engage
- `MUMS_HERMES_SKILL_SHEETS.md` §1 — full discipline philosophy