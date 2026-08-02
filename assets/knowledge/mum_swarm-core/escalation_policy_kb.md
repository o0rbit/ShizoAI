---
slug: escalation_policy_kb
title: "Escalation Policy KB"
version: 0.1.0
owner_crew: "MUMS-C-M-11 CockpitComms"
owner_agent: "MUMS-A-M-11-07 IncidentCommsLead"
update_cadence: "rare"
audience: "tier-3, operator-skills, cockpit"
side_effect_class: "R0"
tags: ["mums", "escalation", "policy", "matrix"]
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_AGENT_ROSTER_PLAN.md
  - MUMS_HERMES_SKILL_SHEETS.md
---
# Escalation Policy KB

> Source: `MUMS_HERMES_SKILL_SHEETS.md` §4 + §5
> Audience: every Tier-3 crew + every operator-facing skill + CockpitComms
> Owner crew: `MUMS-C-M-11 CockpitComms`
> Update cadence: rarely; only on policy change

## Purpose

Single source of truth for what gets escalated, to whom, and via which
channel. If you emit an alert, consult this KB first.

## The 6-level ladder

| Level | Name           | Channels                                              | Action                                       |
|-------|----------------|-------------------------------------------------------|----------------------------------------------|
| 0     | log            | audit chain                                           | log only                                     |
| 1     | matrix-notify  | Matrix room                                           | post digest message                          |
| 2     | matrix-alert   | Matrix room + Spherion bubble                        | tagged alert, persist                        |
| 3     | multi-channel  | Matrix + Spherion + email/telegram + Grafana incident | operator paged, snapshot attached            |
| 4     | auto-pause     | all Level 3 + ExecutionDesk auto-pauses R4           | awaits operator resume                       |
| 5     | kill-switch    | all Level 4 + Hermes `mums-emergency-stop` auto-engage| all R4 blocked, paper-only mode              |

## Routing by event class

| Event class                     | Min Level | Owner agent                            |
|---------------------------------|-----------|----------------------------------------|
| Ticker liveness > 5min          | 2         | F-01-03 TickerLivenessWatch            |
| Heartbeat older than 60s        | 2         | F-09-09 AuditLogRotator                |
| Funding rate > ±0.1%/8h        | 2         | F-01-04 FundingRateMonitor             |
| Stablecoin depeg > 50bp         | 3         | F-01-06 StablecoinPegSentinel          |
| Bridge incident                 | 3         | F-04-05 BridgeActivityWatcher          |
| Audit chain integrity break     | 4         | M-04-04 AuditChainIntegrityVerifier    |
| VaR breach > 2×                 | 4         | C-06-01 VaRCalculator                  |
| Drawdown > 18%                  | 4         | M-01-04 DrawdownWatchdog               |
| Broker API timeout              | 3         | F-01-09 ExchangeHealthWatcher          |
| Latency p99 > 2× baseline       | 2         | M-06-09 ExecutionLatencyMonitor        |
| Critical RSS keyword match      | 3         | F-07-04 CrisisNewsClassifier           |
| Regime flip within 1h           | 2         | F-03-04 RegimeDetector                 |
| Storage budget > 90%            | 2         | F-09-08 StorageBudgetReporter          |
| Token approval > expected       | 3         | M-03-07 ContractApprovalAuditor        |
| Mempool sandwich pattern        | 3         | M-03-01 MempoolSandwichDetector        |
| Kill-switch auto-engage         | 5         | M-01-07 KillSwitchOperator             |

## Quiet hours policy

Default quiet hours (operator persona = quiet):

```yaml
quiet_hours:
  weekday: { start: "22:00", end: "07:00", tz: "Europe/Berlin" }
  weekend: { start: "00:00", end: "00:00" }   # all weekend
  holidays: ["01-01", "12-24", "12-25", "12-31"]
  max_level_during_quiet: 2
  override_keyword: "MUM-STOP"
```

During quiet hours, Level 3+ events are queued and released at quiet-end
with a digest. The keyword `MUM-STOP` (or its bilingual equivalents)
breaks silence.

## Operator personas

| Persona     | Digest cadence                      | Max escalation |
|-------------|--------------------------------------|----------------|
| quiet       | 08:30 weekdays                      | 2 quiet / 3 active |
| active      | 08:30 / 12:30 / 17:30 weekdays      | 3 quiet / 4 active |
| crisis      | every 30min during market hours     | 4 quiet / 5 active |

## See also

- `MUMS_HERMES_SKILL_SHEETS.md` §4 + §5 — ladder + quiet hours
- `operator_discipline_kb` — personas in detail
- `kill_switch_protocol_kb` — Level 5 protocol