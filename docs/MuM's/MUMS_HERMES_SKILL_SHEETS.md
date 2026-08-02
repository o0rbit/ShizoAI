# MuM's Hermes Skill Sheets
# Multiple-unified-Master'Swarm / Megalodon planning artifact

Status: concept draft v0.1
Scope: machine-checkable skill-sheet contract for the Hermes-side operator surface.
Target length: ~30 skill sheets covering status, scheduling, daily/weekly/monthly
rhythm, emergency stop, audit, replay, cross-crew management, model tiers,
knowledge sync, risk veto, market observation, kill switch.

Source anchors:
  - MUMS_MULTIPLE_UNIFIED_MASTERSWARM_CONCEPT.md
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_TOOL_OWNERSHIP_MATRIX.csv
  - MUMS_AGENT_ROSTER_PLAN.md
  - MUMS_TRADING_MCP_STACK_AUDIT.md
  - MUMS_INITIATION_MASTER_MCP_TOOL_IDEA.md
  - MEGALODON_SKILL_REDUCTION.md
  - addons/agent/shizoai-react/skills/ (ShizoAI skill surface)

---

## 0. Purpose

The MuM's swarm runs autonomously 24/7. The operator (Helge, human) must NOT
micromanage daily trades. The operator's job is to:

- confirm the swarm is alive and behaving
- react to escalations
- adjust policy over weeks/months
- approve migrations and promotions
- engage the kill switch when reality diverges from the model

This document defines the Hermes skill sheets that give the operator those
levers without dragging them into per-trade decisions. Every skill has
explicit side-effect class, owner crew, guardrails, and failure modes.

**Hard rule:** No Hermes skill sheet ever calls an R4 (market execution)
tool directly. All execution is mediated by MuM's Tier-3 ExecutionDesk
(`MUMS-C-M-06`) with required co-sign from RiskPortfolio + ComplianceSecurity.
Hermes can pause, resume, validate, override veto, or kill-switch — but it
never places an order itself.

### 0.1 Philosophy Alignment (Tesla 3-6-9 / 27 / 321 / 963)

This file is the operator-side companion to `MUMS_AGENT_ROSTER_PLAN.md`.
All skill sheets respect the same numerology invariants:

- **27 super-crews** (9 Tier-1 Foundation + 6 Tier-2 Coordinator + 12 Tier-3 Meta)
- **321 home agents** (81 + 108 + 132)
- **963 activation slots** (321 × 3 max activations per agent)
- **Tesla 3-6-9 reverse = 369**: every operator action flows through the
  torus return — observe (3) → reason (6) → act (9) → loop.

Every skill declares its owner at the agent-and-crew level
(`MUMS-A-...` + `MUMS-C-...`), so the 27/321/963 invariants are auditable
end-to-end from the operator's chat to the swarm's lowest-level tool call.

---

## 1. Operator Discipline Philosophy

### 1.1 The "do not micromanage" contract

The operator SHOULD default to these modes:

- **Morning brief only** — read `mums-daily-digest` once after market open.
- **Weekly strategy review** — run `mums-weekly-strategy` once a week.
- **Monthly postmortem** — run `mums-monthly-postmortem` once a month.
- **On escalation only** — react when `mums-escalation-policy` produces a
  Level 2/3 alert.

The operator SHOULD NOT default to:

- polling `mums-status` more than 4×/day
- running `mums-trace` for individual trades
- asking the swarm for trade ideas

If the operator finds themselves doing any of the "SHOULD NOT" actions more
than twice a week, `mums-quiet-hours` and `mums-escalation-policy` need to
be retuned.

### 1.2 Decision boundaries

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

---

## 2. Skill Sheet Taxonomy

Skills are grouped into 10 functional clusters:

| Cluster | Prefix        | Purpose                                  | Default side-effect |
|---------|---------------|------------------------------------------|---------------------|
| A       | `mums-status` | Read-only observability                  | R0                  |
| B       | `mums-roster` | Roster, crew, agent, activation mgmt     | R3 (operator)       |
| C       | `mums-sched`  | Schedule & trigger management            | R3                  |
| D       | `mums-boot`   | Initiation, validation, migration        | R3                  |
| E       | `mums-rhythm` | Daily / weekly / monthly review          | R0/R2               |
| F       | `mums-stop`   | Pause, kill switch, emergency            | R5                  |
| G       | `mums-audit`  | Audit chain, replay, incident            | R0/R3               |
| H       | `mums-risk`   | Veto override, blast radius, preflight   | R3/R5               |
| I       | `mums-model`  | Model tier, budget, resource             | R3                  |
| J       | `mums-mem`    | Knowledge sync, memory recall            | R3                  |
| K       | `mums-world`  | External-world observation               | R0                  |

Side-effect classes (from `MUMS_CAPABILITY_BUNDLES.yaml`):

- **R0_read_only** — search / list / get / status / count.
- **R1_analysis_compute** — pure calculation, simulation.
- **R2_append_only** — append audit/journal/feedback without market effect.
- **R3_state_write** — create/update/delete non-market state.
- **R4_execution_market** — place / cancel / close / modify orders.
- **R5_admin_shell_or_system** — shell, MCP publishing, kill switch.

---

## 3. Trigger Taxonomy

Every skill declares which trigger categories may invoke it. Triggers are
either operator-initiated (chat / slash / cron) or swarm-emitted (event bus,
circuit breaker, scheduled).

| Trigger type    | Examples                                          | Owner skill             |
|-----------------|---------------------------------------------------|-------------------------|
| `chat`          | operator types `/mums-status`                     | every skill             |
| `slash`         | Hermes slash command                              | every skill             |
| `cron`          | scheduled task                                    | `mums-schedule`         |
| `event`         | Matrix room event, MQTT message, broker alert     | `mums-incident-declare` |
| `circuit`       | tradeus circuit breaker, Akel drift alarm         | `mums-emergency-stop`   |
| `market_event`  | price level, VIX threshold, news shock            | `mums-schedule` trigger |
| `rss_event`     | RSSHub macro/news feed hit                        | `mums-world-rss-watch`  |
| `time_window`   | market open/close, weekend, holidays              | `mums-schedule`         |

---

## 4. Escalation Ladder

Each escalation level defines what Hermes does. The swarm auto-emits, but
Hermes executes the routing.

| Level | Name           | Channels                                              | Action                                       |
|-------|----------------|-------------------------------------------------------|----------------------------------------------|
| 0     | log            | audit chain                                           | log only                                     |
| 1     | matrix-notify  | Matrix room                                           | post digest message                          |
| 2     | matrix-alert   | Matrix room + Spherion bubble                        | tagged alert, persist                        |
| 3     | multi-channel  | Matrix + Spherion + email/telegram + Grafana incident | operator paged, snapshot attached            |
| 4     | auto-pause     | all Level 3 + ExecutionDesk auto-pauses R4           | awaits operator resume                       |
| 5     | kill-switch    | all Level 4 + Hermes `mums-emergency-stop` auto-engage| all R4 blocked, paper-only mode              |

The operator can override auto-engagement of Level 4/5 via
`mums-emergency-stop --dry-run` or by pre-setting
`mums-quiet-hours --allow-level=N`.

---

## 5. Quiet Hours Policy

`mums-quiet-hours` lets the operator define when the swarm may NOT escalate.
Default values:

```yaml
quiet_hours_default:
  weekday: { start: "22:00", end: "07:00", tz: "Europe/Berlin" }
  weekend: { start: "00:00", end: "00:00", tz: "Europe/Berlin" }   # all weekend
  holidays:
    - "01-01"   # new year
    - "12-24"   # christmas eve
    - "12-25"   # christmas
    - "12-31"   # new year's eve
  max_level_during_quiet_hours: 2
  override_keyword: "MUM-STOP"   # operator can type this to break silence
```

During quiet hours only Level ≤ 2 events are emitted. Level 3+ are queued
and released at quiet-hours end with a digest. The keyword `MUM-STOP` (or
its bilingual equivalents) breaks silence.

---

## 6. Persona Profiles

The skill sheets support three operator personas. The persona is set via
`mums-quiet-hours --persona=<name>`.

### 6.1 Quiet Operator (default)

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

### 6.2 Active Operator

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

### 6.3 Crisis Manager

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

---

## 7. Skill Sheets

Each skill sheet follows this template:

```yaml
---
id: <skill-id>
cluster: <A..K>
side_effect_class: [R0|R1|R2|R3|R4|R5]
owner_crew: <MUMS-C-... or null>
owner_agent: <MUMS-A-... or null>
requires_cosign_crews: [<crew-ids>]
min_operator_clearance: <0..3>
scheduleable: bool
triggers: [chat, slash, cron, event, circuit, market_event, rss_event, time_window]
related_skills: [<ids>]
fail_mode: <continue|abort|escalate|critical>
---
```

Skill sheets are listed by cluster, then numeric order.

---

### Cluster A — Status & Observation (Read-Only)

#### A-01: `mums-status`

```yaml
---
id: mums-status
cluster: A
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-11 CockpitComms
owner_agent: MUMS-A-M-11-01 HeartbeatOperator
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-roster, mums-trace, mums-execution-health,
                 mums-data-quality, mums-market-condition]
fail_mode: continue
---
```

- **Purpose:** One-shot read-only snapshot of swarm health.
- **Inputs:**
  - `scope`: `swarm` | `crew:<id>` | `agent:<id>` | `bundle:<id>`
  - `since`: ISO timestamp (default: now-1h)
  - `format`: `compact` | `json` | `matrix` | `grafana-deeplink`
- **Outputs:**
  - swarm alive flag (last heartbeat)
  - missing MCP servers/tools
  - active R4 (execution) calls in last `since`
  - active kill-switch flag
  - circuit breaker state
  - per-crew liveness matrix
  - per-agent last-task timestamp
  - data freshness snapshot
  - next scheduled run summary
- **Side effects:** none (R0).
- **Guardrails:**
  - never logs raw tool arguments
  - never reveals credentials
  - truncates large lists at 100 entries
- **Example:**
  ```
  /mums-status scope=swarm since=24h format=matrix
  ```
- **Failure modes:**
  - MCP server unreachable → mark as `unreachable`, continue
  - timeout → return partial snapshot with explicit `truncated:true`
  - heartbeat older than 60s → escalate to Level 2

#### A-02: `mums-trace`

```yaml
---
id: mums-trace
cluster: A
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-11 CockpitComms
owner_agent: MUMS-A-M-11-04 ReportDigestBuilder
requires_cosign_crews: []
min_operator_clearance: 1
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-status, mums-replay-session, mums-audit-trail]
fail_mode: continue
---
```

- **Purpose:** Trace a single decision through the swarm.
- **Inputs:**
  - `decision_id` (from audit chain)
  - `depth`: `summary` | `agents` | `tools` | `full`
  - `format`: `compact` | `matrix` | `spherion-bubble`
- **Outputs:**
  - decision timeline (timestamped crew → agent → tool chain)
  - every tool called, with bundle, side-effect class, owner
  - every input/output (truncated)
  - co-sign records from RiskPortfolio + ComplianceSecurity
  - approval status, veto status
  - rejection reason if vetoed
- **Side effects:** none (R0).
- **Guardrails:**
  - never includes raw credentials
  - never includes `agent_shell`/`hermes_execute` arguments (redacts)
  - max trace window: 7 days
- **Example:**
  ```
  /mums-trace decision_id=dc-2026-07-11-00042 depth=tools
  ```

#### A-03: `mums-execution-health`

```yaml
---
id: mums-execution-health
cluster: A
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-06 ExecutionDesk
owner_agent: MUMS-A-M-06-09 ExecutionLatencyMonitor
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [chat, slash, cron, circuit]
related_skills: [mums-status, mums-data-quality, mums-incident-declare]
fail_mode: escalate
---
```

- **Purpose:** Per-venue broker/bot/Hummingbot liveness.
- **Inputs:**
  - `venue`: `all` | `binance` | `kraken` | `bybit` | `alpaca` | `ibkr`
    | `mt5` | `paper` | `hummingbot`
  - `since`: ISO timestamp (default: now-1h)
- **Outputs:**
  - last order timestamp per venue
  - fill rate over `since`
  - average latency
  - error rate by class
  - Hummingbot bot states
  - MT5 connection state
  - paper venue divergence vs live
  - heartbeat age
- **Side effects:** none (R0).
- **Failure modes:**
  - any heartbeat older than 5 min → Level 2
  - error rate > 5% → Level 3 + auto-suggest pause
  - latency p99 > 2× baseline → Level 2

#### A-04: `mums-data-quality`

```yaml
---
id: mums-data-quality
cluster: A
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-F-09 DataOps
owner_agent: MUMS-A-F-09-08 StorageBudgetReporter
requires_cosign_crews: []
min_operator_clearance: 1
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-status, mums-execution-health]
fail_mode: escalate
---
```

- **Purpose:** Freshness and completeness of every data feed.
- **Inputs:**
  - `feed`: `all` | `binance-spot` | `kraken-spot` | `mt5-fx` | `rss-macro`
    | `rss-news` | `elastic-news` | `spherion-kb` | `pg-prices`
    | `akel-predictions` | `quantlib-curves`
- **Outputs:**
  - last successful ingest timestamp
  - expected vs actual ingest rate
  - missing entries / gaps
  - hash mismatch alerts (corruption)
  - storage used vs budget per feed
- **Side effects:** none (R0).
- **Failure modes:**
  - feed older than expected interval → Level 2
  - corruption detected → Level 3
  - storage budget > 90% → Level 2

#### A-05: `mums-market-condition`

```yaml
---
id: mums-market-condition
cluster: A
side_effect_class: [R0_read_only, R1_analysis_compute]
owner_crew: MUMS-C-F-01 MarketDataCrew
owner_agent: MUMS-A-F-01-09 ExchangeHealthWatcher
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [chat, slash, cron, market_event, time_window]
related_skills: [mums-status, mums-execution-health]
fail_mode: continue
---
```

- **Purpose:** Current macro/regime snapshot.
- **Inputs:**
  - `scope`: `all` | `crypto` | `fx` | `equities` | `commodities`
  - `depth`: `summary` | `full`
- **Outputs:**
  - current regime classification (tradeus `detect_market_regime`)
  - fear & greed index
  - VIX, MOVE, crypto vol regime
  - top movers
  - sector rotation summary
  - cross-asset correlation shock
  - macro calendar upcoming
- **Side effects:** none (R0/R1).
- **Failure modes:**
  - regime flips within window → highlight + escalate to Level 2
  - VIX/MOVE spikes > threshold → Level 2

#### A-06: `mums-world-rss-watch`

```yaml
---
id: mums-world-rss-watch
cluster: A
side_effect_class: [R0_read_only, R2_append_only]
owner_crew: MUMS-C-F-07 NewsDesk
owner_agent: MUMS-A-F-07-01 RSSHubCurator
requires_cosign_crews: []
min_operator_clearance: 1
scheduleable: true
triggers: [chat, slash, cron, rss_event]
related_skills: [mums-market-condition, mums-incident-declare]
fail_mode: escalate
---
```

- **Purpose:** Live RSSHub feed watch with alert triggers.
- **Inputs:**
  - `sources`: comma-separated feed IDs or `all`
  - `keywords`: alert keywords (any-of / all-of / regex)
  - `severity`: `low` | `medium` | `high` | `critical`
  - `window`: how long to watch (default 24h)
- **Outputs:**
  - matching items
  - alert digest
  - suggested escalation level
- **Side effects:** append to audit chain (R2).
- **Failure modes:**
  - critical keyword match → auto-escalate to Level 3
  - feed unreachable → Level 2 if persistent

---

### Cluster B — Roster & Crew Management

#### B-01: `mums-roster`

```yaml
---
id: mums-roster
cluster: B
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-05 HermesStateInspector
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-status, mums-xcrew-list, mums-bundle-show]
fail_mode: continue
---
```

- **Purpose:** Show current 27-crew / 321-agent roster.
- **Inputs:**
  - `view`: `summary` | `tier-breakdown` | `crew-detail` | `agent-detail`
  - `tier`: `all` | `foundation` | `coordinator` | `meta`
  - `crew_id`: optional filter
  - `bundle`: optional filter
- **Outputs:**
  - crew roster (size, bundle, owner agents)
  - agent roster (role, bundles, cross-crew activations, model tier)
  - missing crews / agents vs target
  - invariants check (27/321/963)
- **Side effects:** none (R0).
- **Guardrails:** never prints raw tool lists of an agent; only bundle IDs.

#### B-02: `mums-xcrew-list`

```yaml
---
id: mums-xcrew-list
cluster: B
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-05 HermesStateInspector
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-roster, mums-xcrew-add, mums-xcrew-remove]
fail_mode: continue
---
```

- **Purpose:** List cross-crew activations for a given agent.
- **Inputs:**
  - `agent_id` or `crew_id`
- **Outputs:**
  - agent's primary crew
  - secondary crew activations (max 3)
  - effective bundle set (intersection)
  - effective side-effect ceiling
  - warnings about activation rules violated

#### B-03: `mums-xcrew-add`

```yaml
---
id: mums-xcrew-add
cluster: B
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-04 HermesPlanTaskLauncher
requires_cosign_crews: [MUMS-C-M-01 RiskPortfolio, MUMS-C-M-02 ComplianceSecurity]
min_operator_clearance: 2
scheduleable: false
triggers: [chat, slash]
related_skills: [mums-xcrew-list, mums-xcrew-remove, mums-blast-radius]
fail_mode: abort
---
```

- **Purpose:** Add a cross-crew activation to an agent.
- **Inputs:**
  - `agent_id`
  - `target_crew_id`
  - `priority`: `1..3`
  - `reason`: human-readable justification
  - `expires_at`: ISO timestamp (optional)
- **Outputs:**
  - new activation ID
  - updated effective capability set
  - pre-flight risk veto result
- **Side effects:** R3 — modifies agent's `meta.xcrews` via
  `bubble_update` (Spherion) + audit append.
- **Guardrails:**
  - max 3 secondary activations per agent (validator enforces)
  - no R4/R5 promotion via `consumer` crew (validator enforces)
  - requires cosign from M-01 + M-02 before apply
  - dry-run by default; `apply=true` required to commit
- **Failure modes:**
  - would exceed 3 activations → reject
  - would promote R3→R4 implicitly → reject
  - cosign denied → reject

#### B-04: `mums-xcrew-remove`

```yaml
---
id: mums-xcrew-remove
cluster: B
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-04 HermesPlanTaskLauncher
requires_cosign_crews: [MUMS-C-M-01 RiskPortfolio]
min_operator_clearance: 2
scheduleable: false
triggers: [chat, slash]
related_skills: [mums-xcrew-list, mums-xcrew-add]
fail_mode: abort
---
```

- **Purpose:** Remove a cross-crew activation from an agent.
- **Inputs:**
  - `agent_id`
  - `target_crew_id`
- **Outputs:**
  - removed activation ID
  - effective capability set after removal
  - audit chain update
- **Side effects:** R3.
- **Guardrails:**
  - cannot remove the only remaining activation (agent must have ≥ 1 crew)
  - cannot remove primary crew via this skill
  - requires RiskPortfolio cosign

#### B-05: `mums-bundle-show`

```yaml
---
id: mums-bundle-show
cluster: B
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-05 HermesStateInspector
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-roster, mums-bundle-resolve]
fail_mode: continue
---
```

- **Purpose:** Show a capability bundle's full definition.
- **Inputs:**
  - `bundle_id`: `B00`..`B11`
  - `include_tools`: bool (default false)
- **Outputs:**
  - bundle metadata (sphere, plane, label, side-effect class)
  - tool_sources (MCP servers + allow/deny)
  - owner crews
  - consumer crews
  - handoff targets
  - if `include_tools`: list of MCP tool names

#### B-06: `mums-bundle-resolve`

```yaml
---
id: mums-bundle-resolve
cluster: B
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-05 HermesStateInspector
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-bundle-show, mums-roster]
fail_mode: continue
---
```

- **Purpose:** Resolve effective tool set for an agent given its primary
  crew + cross-crew activations.
- **Inputs:**
  - `agent_id`
- **Outputs:**
  - effective bundle IDs (intersection)
  - effective MCP tool names (intersection)
  - effective side-effect ceiling
  - warnings / denied tools with reason
- **Guardrails:** never lists tools the agent cannot reach; only effective set.

#### B-07: `mums-fork-crew`

```yaml
---
id: mums-fork-crew
cluster: B
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-04 HermesPlanTaskLauncher
requires_cosign_crews: [MUMS-C-M-01 RiskPortfolio, MUMS-C-M-02 ComplianceSecurity]
min_operator_clearance: 3
scheduleable: false
triggers: [chat, slash]
related_skills: [mums-xcrew-add, mums-roster, mums-blast-radius]
fail_mode: abort
---
```

- **Purpose:** A/B fork of a crew (e.g. for strategy A/B testing).
- **Inputs:**
  - `source_crew_id`
  - `fork_name`
  - `override_bundles`: optional list
  - `override_agents`: optional list
- **Outputs:**
  - new crew ID `MUMS-C-<TIER>-<NN>-fork-<name>`
  - diff vs source
  - resource cost estimate
  - sandbox/canary boundary
- **Side effects:** R3 — creates a new crew + new agents with
  `MUMS-A-...-fork-...` IDs.
- **Guardrails:**
  - forks cannot have R4 unless source has R4 AND operator clears Level 3
  - max 3 concurrent forks per crew
  - auto-expires after 30 days unless promoted or killed
- **Failure modes:**
  - would exceed roster target → reject
  - resource cost > 2× source → escalate

---

### Cluster C — Schedule & Trigger Management

#### C-01: `mums-schedule`

```yaml
---
id: mums-schedule
cluster: C
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-01 HermesScheduleCurator
requires_cosign_crews: []
min_operator_clearance: 1
scheduleable: false
triggers: [chat, slash]
related_skills: [mums-bootstrap-init, mums-daily-digest,
                 mums-weekly-strategy, mums-emergency-stop]
fail_mode: abort
---
```

- **Purpose:** Create/update/delete scheduled tasks for the swarm.
- **Inputs:**
  - `task_id`
  - `action`: `create` | `update` | `delete` | `pause` | `resume` | `list`
  - `cron`: standard 5-field cron string
  - `tz`: timezone (default Europe/Berlin)
  - `skill`: which MuM's skill to invoke
  - `args`: skill arguments (json)
  - `risk_mode`: `paper-only` | `gated-live` | `locked`
  - `enabled`: bool
- **Outputs:**
  - schedule record
  - next N fire times
  - conflict warnings (overlapping tasks)
  - estimated resource cost per fire
- **Side effects:** R3 — writes schedule entry in `schedule_shizoai_crews`.
- **Guardrails:**
  - cannot schedule R4 actions directly; must use MuM's task via
    `risk_mode=gated-live` + co-sign
  - max 200 active schedules
  - any schedule touching R4 requires `mums-blast-radius` first
- **Example:**
  ```
  /mums-schedule action=create task_id=mums-morning \
      cron="30 8 * * 1-5" tz="Europe/Berlin" \
      skill=mums-daily-digest args={"scope":"swarm"}
  ```

#### C-02: `mums-trigger`

```yaml
---
id: mums-trigger
cluster: C
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-02 HermesTriggerCurator
requires_cosign_crews: [MUMS-C-M-01 RiskPortfolio]
min_operator_clearance: 2
scheduleable: false
triggers: [chat, slash]
related_skills: [mums-schedule, mums-blast-radius]
fail_mode: escalate
---
```

- **Purpose:** Define event-based triggers (price, VIX, RSS hit, drawdown).
- **Inputs:**
  - `trigger_id`
  - `source`: `price` | `vix` | `move` | `fear-greed` | `rss-keyword`
    | `drawdown` | `var` | `circuit-breaker` | `funding-rate`
    | `whale-movement` | `news-shock` | `broker-error-rate`
  - `condition`: comparison or regex
  - `severity`: `info` | `warn` | `alert` | `critical`
  - `target_skill`: which MuM's skill to invoke
  - `target_args`: optional
  - `cooldown_seconds`
- **Outputs:**
  - trigger record
  - estimated alert volume
  - pre-flight risk veto result
- **Side effects:** R3.
- **Guardrails:**
  - critical triggers auto-pause R4 unless `risk_mode=gated-live`
  - max 100 active triggers
  - requires RiskPortfolio cosign
- **Example:**
  ```
  /mums-trigger action=create trigger_id=vix-spike \
      source=vix condition=">30" severity=alert \
      target_skill=mums-market-condition \
      target_args={"scope":"all","depth":"summary"} \
      cooldown_seconds=900
  ```

#### C-03: `mums-schedule-pause`

```yaml
---
id: mums-schedule-pause
cluster: C
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-01 HermesScheduleCurator
requires_cosign_crews: []
min_operator_clearance: 1
scheduleable: false
triggers: [chat, slash]
related_skills: [mums-schedule, mums-emergency-stop]
fail_mode: abort
---
```

- **Purpose:** Pause one or all schedules without deleting them.
- **Inputs:**
  - `task_id`: optional (omit for "all")
  - `reason`: human-readable
  - `until`: ISO timestamp (optional; default indefinite)
- **Outputs:**
  - paused schedule IDs
  - ETA of next would-be fires
- **Side effects:** R3 — flips `enabled=false` on schedule record.
- **Guardrails:** does NOT pause R4 execution; that requires
  `mums-pause-execution`. Schedule pause only stops skill fires.
- **Failure modes:**
  - trying to pause a non-existent schedule → reject
  - trying to pause `mums-emergency-stop` schedule → reject (always-on)

#### C-04: `mums-schedule-resume`

```yaml
---
id: mums-schedule-resume
cluster: C
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-01 HermesScheduleCurator
requires_cosign_crews: [MUMS-C-M-01 RiskPortfolio]
min_operator_clearance: 1
scheduleable: false
triggers: [chat, slash]
related_skills: [mums-schedule-pause]
fail_mode: abort
---
```

- **Purpose:** Resume paused schedules.
- **Inputs:**
  - `task_id`: optional (omit for "all paused")
  - `fire_lost`: `drop` | `run-now` | `queue`
- **Outputs:** resumed schedule IDs, catch-up plan.
- **Side effects:** R3.
- **Guardrails:**
  - requires RiskPortfolio cosign
  - cannot resume a schedule that triggers R4 unless
    `risk_mode=gated-live` is set on that schedule
  - `fire_lost=run-now` requires `blast_radius_check=true`

---

### Cluster D — Bootstrap, Validation, Migration

#### D-01: `mums-bootstrap-init`

```yaml
---
id: mums-bootstrap-init
cluster: D
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-04 HermesPlanTaskLauncher
requires_cosign_crews: [MUMS-C-M-02 ComplianceSecurity]
min_operator_clearance: 3
scheduleable: true
triggers: [chat, slash]
related_skills: [mums-bootstrap-validate, mums-bootstrap-migrate,
                 mums-status, mums-emergency-stop]
fail_mode: critical
---
```

- **Purpose:** Invoke `mums_initiation_kickoff` to bootstrap the 27-crew /
  321-agent swarm from approved templates.
- **Inputs:**
  - `task_prompt`: human-readable intent
  - `template_set`: `mums-v0.1-megalodon` (default)
  - `default_llm`: fallback model
  - `model_tiers`: `{ light, standard, heavy }`
  - `enabled_mcp_servers`: list (must include all 8 trading-mcp servers
    — `quantlib-mcp`, `alphaarena-mcp`, `nodeeditor-mcp`, `papervenue-mcp`,
    `broker-mcp`, `geopolitical-mcp`, `personas-mcp`, `sentiment-mcp` —
    plus `akel`, `terra`, `rsshub`, `searxng`, `elasticsearch`, `minio`,
    `spherion`, `matrix-synapse`, `grafana`, `hummingbot`, `tradeus`)
  - `dry_run`: bool (default true)
  - `apply`: bool (must be true to commit)
  - `schedule_policy`: `none` | `once | `daily` | `market-hours`
    | `custom`
  - `risk_mode`: `locked` | `paper-only` | `gated-live`
  - `report_room`: Matrix room ID
- **Outputs:**
  - import diff (created/updated/skipped)
  - missing MCP servers/tools
  - model allocation summary
  - schedule summary
  - denied high-risk capability requests
  - next required human action
- **Side effects:** R3 — creates/updates agents, crews, schedules.
  Triggers `MUMS_BOOTSTRAP_VALIDATION` task on success.
- **Guardrails:**
  - dry-run by default; `apply=true` required to commit
  - ComplianceSecurity cosign required
  - missing MCP server → mark affected crews blocked, never silent
  - cannot run while R4 is live (`gated-live`) unless explicit operator
    override (`force_apply=true` + clearance 3)
- **Failure modes:**
  - missing server critical → critical fail, abort import
  - missing server optional → degrade, continue with warning
  - roster invariant violation → reject import

#### D-02: `mums-bootstrap-validate`

```yaml
---
id: mums-bootstrap-validate
cluster: D
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-05 HermesStateInspector
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-bootstrap-init, mums-bootstrap-migrate]
fail_mode: continue
---
```

- **Purpose:** Dry-run validation of the 16 invariants from
  `MUMS_AGENT_ROSTER_PLAN.md` §11, without writing anything.
- **Inputs:**
  - `checks`: optional subset (default all)
  - `format`: `compact`

 | `daily` | `market-hours`
    | `custom`
  - `risk_mode`: `locked` | `paper-only` | `gated-live`
  - `report_room`: Matrix room ID
- **Outputs:**
  - import diff (created/updated/skipped)
  - missing MCP servers/tools
  - model allocation summary
  - schedule summary
  - denied high-risk capability requests
  - next required human action
- **Side effects:** R3 — creates/updates agents, crews, schedules.
  Triggers `MUMS_BOOTSTRAP_VALIDATION` task on success.
- **Guardrails:**
  - dry-run by default; `apply=true` required to commit
  - ComplianceSecurity cosign required
  - missing MCP server → mark affected crews blocked, never silent
  - cannot run while R4 is live (`gated-live`) unless explicit operator
    override (`force_apply=true` + clearance 3)
- **Failure modes:**
  - missing server critical → critical fail, abort import
  - missing server optional → degrade, continue with warning
  - roster invariant violation → reject import

#### D-02: `mums-bootstrap-validate`

```yaml
---
id: mums-bootstrap-validate
cluster: D
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-05 HermesStateInspector
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-bootstrap-init, mums-bootstrap-migrate]
fail_mode: continue
---
```

- **Purpose:** Dry-run validation of the 16 invariants from
  `MUMS_AGENT_ROSTER_PLAN.md` §11, without writing anything.
- **Inputs:**
  - `checks`: optional subset (default all)
  - `format`: `compact` | `matrix` | `grafana-deeplink`
- **Outputs:**
  - per-check verdict (PASS/FAIL/WARN)
  - count of hard rejects vs soft rejects
  - count of warnings
  - recommended actions
- **Side effects:** none (R0).
- **Failure modes:** never blocks; reports only.

#### D-03: `mums-bootstrap-migrate`

```yaml
---
id: mums-bootstrap-migrate
cluster: D
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-04 HermesPlanTaskLauncher
requires_cosign_crews: [MUMS-C-M-02 ComplianceSecurity, MUMS-C-M-04 JournalAudit]
min_operator_clearance: 3
scheduleable: false
triggers: [chat, slash]
related_skills: [mums-bootstrap-init, mums-bootstrap-validate,
                 mums-xcrew-add, mums-roster]
fail_mode: critical
---
```

- **Purpose:** Migrate from Helge v1 (11 crews / 53 agents) to MuM's
  roster (27 crews / 321 agents).
- **Inputs:**
  - `source_dir`: `addons/agent/shizoai/assets/crews-new/`
  - `target_set`: `mums-v0.1-megalodon`
  - `dry_run`: bool (default true)
  - `apply`: bool (must be true)
  - `keep_v1`: bool (default false; if true, v1 stays alongside)
- **Outputs:**
  - mapping table (v1 crew → MuM's anchor crew)
  - promoted agent count
  - newly created agent count
  - knowledge base wiring report
  - cross-crew activation proposal
- **Side effects:** R3 — creates/updates agents/crews per migration plan.
- **Guardrails:**
  - dry-run by default
  - requires ComplianceSecurity + JournalAudit cosign
  - cannot run if R4 is live
  - post-migration: kick off `MUMS_BOOTSTRAP_VALIDATION`

---

### Cluster E — Daily / Weekly / Monthly Rhythm

#### E-01: `mums-daily-digest`

```yaml
---
id: mums-daily-digest
cluster: E
side_effect_class: [R0_read_only, R2_append_only]
owner_crew: MUMS-C-M-11 CockpitComms
owner_agent: MUMS-A-M-11-08 DailyBriefingAuthor
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [cron, time_window]
related_skills: [mums-status, mums-execution-health, mums-market-condition,
                 mums-data-quality, mums-rhythm-summary]
fail_mode: escalate
---
```

- **Purpose:** Morning brief — single daily report for the operator.
- **Inputs:**
  - `scope`: `swarm` | `crew:<id>` | `agent:<id>`
  - `since`: default `now-24h`
  - `format`: `matrix` | `markdown` | `spherion-bubble`
  - `send_to`: Matrix room ID(s)
- **Outputs:** Single digest containing:
  - swarm alive (heartbeat)
  - last 24h P&L per venue
  - fills, rejects, errors
  - top movers, regime classification
  - data freshness snapshot
  - escalation log (Level ≥ 2)
  - any pending operator decisions (e.g. paused-strategy review)
  - next 24h expected events (calendar)
- **Side effects:** R2 — appends digest to audit chain + Spherion.
- **Guardrails:**
  - default cron: `30 8 * * 1-5` Europe/Berlin
  - persona-aware schedule (Quiet/Active/Crisis)
  - never includes raw credentials
  - never includes raw `agent_shell` / `hermes_execute` arguments

#### E-02: `mums-weekly-strategy`

```yaml
---
id: mums-weekly-strategy
cluster: E
side_effect_class: [R0_read_only, R2_append_only]
owner_crew: MUMS-C-M-11 CockpitComms
owner_agent: MUMS-A-M-11-09 WeeklyStrategyDigestAuthor
requires_cosign_crews: []
min_operator_clearance: 1
scheduleable: true
triggers: [cron, time_window]
related_skills: [mums-status, mums-trace, mums-rhythm-summary,
                 mums-daily-digest, mums-blast-radius]
fail_mode: escalate
---
```

- **Purpose:** Weekly strategy review with promotion/demotion candidates.
- **Inputs:**
  - `scope`: `swarm` | `crew:<id>` | `bundle:<id>`
  - `week`: ISO week (default current)
  - `format`: `matrix` | `markdown` | `pdf`
  - `include_strategies`: bool
  - `include_promotions`: bool
- **Outputs:**
  - per-strategy P&L, Sharpe, max drawdown, win rate
  - per-strategy vs benchmark
  - per-crew contribution to P&L
  - top 5 promotion candidates (paper → live)
  - top 5 demotion candidates (live → paper)
  - top 5 decommission candidates (off)
  - strategy correlation matrix
  - capacity / liquidity warnings
  - recommended risk budget adjustments
- **Side effects:** R2 — appends to audit + Spherion.
- **Guardrails:**
  - default cron: `0 10 * * 6` Saturday Europe/Berlin
  - requires operator clearance 1 to view raw trace data
  - promotion candidates require `mums-promote-strategy` follow-up

#### E-03: `mums-monthly-postmortem`

```yaml
---
id: mums-monthly-postmortem
cluster: E
side_effect_class: [R0_read_only, R2_append_only, R3_state_write]
owner_crew: MUMS-C-M-11 CockpitComms
owner_agent: MUMS-A-M-11-10 CrisisBriefingAuthor
requires_cosign_crews: [MUMS-C-M-04 JournalAudit]
min_operator_clearance: 2
scheduleable: true
triggers: [cron, time_window]
related_skills: [mums-weekly-strategy, mums-trace, mums-audit-trail,
                 mums-incident-replay]
fail_mode: critical
---
```

- **Purpose:** Monthly deep postmortem + audit-chain integrity check.
- **Inputs:**
  - `month`: `YYYY-MM` (default current)
  - `format`: `matrix` | `markdown` | `pdf` | `grafana-deeplink`
- **Outputs:**
  - monthly P&L per venue/strategy
  - monthly VaR breach history
  - monthly incident timeline (Level ≥ 3)
  - audit-chain integrity check result
  - cold-storage archive verification
  - top 10 lessons-learned (LLM-extracted from trace digests)
  - recommended roster adjustments
  - recommended schedule/trigger adjustments
- **Side effects:** R2 + R3 (creates archive entry on Spherion).
- **Guardrails:**
  - default cron: `0 10 * * SUN#1` first Sunday of month
  - JournalAudit cosign required to commit archive
  - missing archive → critical fail

#### E-04: `mums-rhythm-summary`

```yaml
---
id: mums-rhythm-summary
cluster: E
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-11 CockpitComms
owner_agent: MUMS-A-M-11-08 DailyBriefingAuthor
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [chat, slash]
related_skills: [mums-daily-digest, mums-weekly-strategy]
fail_mode: continue
---
```

- **Purpose:** Lightweight rhythm overview (when did last digest/weekly/
  postmortem run, when is the next).
- **Outputs:** schedule + last-run matrix + next-run matrix.

---

### Cluster F — Pause, Kill Switch, Emergency Stop

#### F-01: `mums-pause-execution`

```yaml
---
id: mums-pause-execution
cluster: F
side_effect_class: [R5_admin_shell_or_system]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-06 HermesKillSwitchReceiver
requires_cosign_crews: [MUMS-C-M-06 ExecutionDesk, MUMS-C-M-01 RiskPortfolio]
min_operator_clearance: 2
scheduleable: false
triggers: [chat, slash, circuit]
related_skills: [mums-resume-execution, mums-emergency-stop,
                 mums-incident-declare, mums-status]
fail_mode: critical
---
```

- **Purpose:** Pause ALL R4 (execution) actions across the swarm.
- **Inputs:**
  - `scope`: `all` | `venue:<id>` | `strategy:<id>` | `agent:<id>`
  - `reason`: human-readable (required)
  - `until`: ISO timestamp (optional; default indefinite)
  - `co_sign`: literal `"PAUSE-NOW"` (operator must type this)
- **Outputs:**
  - pause record
  - current open positions (per venue)
  - pending orders (per venue)
  - ETA of any in-flight close
  - notification log
- **Side effects:** R5 — flips ExecutionDesk `paused=true`; emits
  MQTT topic `hermes/cmd/pause`; engages RiskPortfolio kill-switch.
- **Guardrails:**
  - hard-coded minimum clearance 2 (no auto-pause by sub-agents)
  - requires operator co-sign phrase
  - cannot be scheduled (operator-only)
  - in-flight orders are NOT cancelled, only new orders are blocked
  - to also cancel open orders, must use `mums-emergency-stop`
- **Failure modes:**
  - broker unreachable → continue blocking locally, escalate Level 3
  - R4 was already paused → idempotent, no-op

#### F-02: `mums-resume-execution`

```yaml
---
id: mums-resume-execution
cluster: F
side_effect_class: [R5_admin_shell_or_system]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-06 HermesKillSwitchReceiver
requires_cosign_crews: [MUMS-C-M-06 ExecutionDesk, MUMS-C-M-01 RiskPortfolio,
                        MUMS-C-M-02 ComplianceSecurity]
min_operator_clearance: 3
scheduleable: false
triggers: [chat, slash]
related_skills: [mums-pause-execution, mums-emergency-stop,
                 mums-blast-radius, mums-incident-declare]
fail_mode: critical
---
```

- **Purpose:** Resume R4 (execution) after a pause or stop.
- **Inputs:**
  - `co_sign`: literal `"RESUME-RISKED"` (operator must type this)
  - `blast_radius_check`: bool (default true; runs `mums-blast-radius`)
  - `incident_id`: optional (links to incident record)
- **Outputs:**
  - blast-radius report
  - resume readiness verdict
  - new risk budget cap (may be reduced)
- **Side effects:** R5 — flips ExecutionDesk `paused=false`.
- **Guardrails:**
  - clearance 3 (highest)
  - requires ExecutionDesk + RiskPortfolio + ComplianceSecurity cosign
  - blast-radius check mandatory by default
  - resume may DOWNGRADE `risk_mode` to `gated-live` (no auto return
    to fully live without explicit operator override)
  - if blast-radius fails, auto-reject
- **Failure modes:**
  - any cosign crew missing → reject
  - blast-radius RED → reject

#### F-03: `mums-emergency-stop`

```yaml
---
id: mums-emergency-stop
cluster: F
side_effect_class: [R5_admin_shell_or_system]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-06 HermesKillSwitchReceiver
requires_cosign_crews: []   # operator-only, no swarm cosign
min_operator_clearance: 3
scheduleable: false
triggers: [chat, slash, circuit]
related_skills: [mums-pause-execution, mums-incident-declare,
                 mums-status, mums-resume-execution]
fail_mode: critical
---
```

- **Purpose:** Full kill switch — cancel all open orders, flatten
  positions (or reduce-only), block new R4, declare incident.
- **Inputs:**
  - `co_sign`: literal `"MUM-STOP"` (or operator-configured keyword)
  - `flatten`: `cancel-orders-only` | `reduce-only` | `flat-now`
  - `venue`: `all` | `<id>`
  - `incident_id`: optional
  - `quiet`: bool (default false; if true, suppress non-critical alerts)
- **Outputs:**
  - kill-switch engaged timestamp
  - cancel results per venue
  - flatten results per venue (if requested)
  - incident declaration
  - estimated recovery time
  - audit chain entry with all decisions
- **Side effects:** R5 — engages global kill-switch; cancels open orders
  via broker; emits MQTT `hermes/cmd/killswitch`; auto-declares incident
  if not already declared.
- **Guardrails:**
  - **highest-priority skill in the swarm**
  - operator-only, no swarm cosign required
  - co-sign keyword required (no accidental trigger)
  - silent during `quiet_hours` only if `quiet=true`
  - cannot be scheduled (operator must type the keyword)
  - works even when swarm is partially degraded
- **Failure modes:**
  - broker unreachable → emit MQTT emergency to broker,
    attempt cancel via MQ fallback; escalate Level 5
  - cancel partial → keep kill-switch engaged; escalate Level 5
  - audit chain write fails → keep kill-switch engaged, retry async

#### F-04: `mums-incident-declare`

```yaml
---
id: mums-incident-declare
cluster: F
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-11 CockpitComms
owner_agent: MUMS-A-M-11-07 IncidentCommsLead
requires_cosign_crews: [MUMS-C-M-04 JournalAudit]
min_operator_clearance: 1
scheduleable: false
triggers: [chat, slash, event, circuit]
related_skills: [mums-emergency-stop, mums-incident-replay,
                 mums-incident-close, mums-trace]
fail_mode: escalate
---
```

- **Purpose:** Declare an incident, attach trace, gather responders.
- **Inputs:**
  - `severity`: `sev1` | `sev2` | `sev3` | `sev4`
  - `title`
  - `description`
  - `affected_crews`: list
  - `affected_strategies`: list
  - `link_decision_ids`: optional list
  - `auto_engaged_killswitch`: bool (default false)
- **Outputs:**
  - incident ID
  - Matrix room auto-created
  - Spherion galaxy link
  - responder assignment
  - escalation level applied

#### F-05: `mums-incident-close`

```yaml
---
id: mums-incident-close
cluster: F
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-11 CockpitComms
owner_agent: MUMS-A-M-11-07 IncidentCommsLead
requires_cosign_crews: [MUMS-C-M-04 JournalAudit]
min_operator_clearance: 1
scheduleable: false
triggers: [chat, slash]
related_skills: [mums-incident-declare, mums-incident-replay]
fail_mode: escalate
---
```

- **Purpose:** Close an incident with postmortem + lessons-learned.
- **Inputs:**
  - `incident_id`
  - `postmortem_path`: optional
  - `lessons_learned`: list
  - `action_items`: list (with owner + due date)
- **Outputs:**
  - incident closure record
  - lessons-learned indexed in Spherion
  - action items routed to crews

---

### Cluster G — Audit, Replay, Trace

#### G-01: `mums-audit-trail`

```yaml
---
id: mums-audit-trail
cluster: G
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-04 JournalAudit
owner_agent: MUMS-A-M-04-08 AuditQueryBuilder
requires_cosign_crews: []
min_operator_clearance: 1
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-trace, mums-replay-session, mums-incident-replay]
fail_mode: continue
---
```

- **Purpose:** Search/filter/export the audit chain.
- **Inputs:**
  - `since`, `until`
  - `actor`: `agent:<id>` | `crew:<id>` | `operator`
  - `side_effect_class`: list
  - `tool`: optional
  - `decision_id`: optional
  - `format`: `compact` | `json` | `csv` | `grafana-deeplink`
  - `export_to`: optional Matrix/Spherion/MinIO path
- **Outputs:**
  - matching audit entries
  - summary stats (count by class, by crew)
- **Side effects:** none (R0); export may write to R2/R3 sink.
- **Guardrails:**
  - never exports raw credentials
  - never exports raw `agent_shell` / `hermes_execute` arguments (redacts)
  - audit chain read-only; entries are append-only by design

#### G-02: `mums-replay-session`

```yaml
---
id: mums-replay-session
cluster: G
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-04 JournalAudit
owner_agent: MUMS-A-M-04-02 AuditChainSigner
requires_cosign_crews: [MUMS-C-M-01 RiskPortfolio, MUMS-C-M-02 ComplianceSecurity]
min_operator_clearance: 2
scheduleable: false
triggers: [chat, slash]
related_skills: [mums-trace, mums-audit-trail, mums-incident-replay,
                 mums-fork-crew]
fail_mode: abort
---
```

- **Purpose:** Replay a previous decision in a sandbox crew.
- **Inputs:**
  - `decision_id`
  - `sandbox_crew`: fork target (default: `M-08 StrategyLab`)
  - `inputs_overrides`: optional (for what-if)
  - `dry_run`: bool (default true)
- **Outputs:**
  - replay timeline
  - delta vs original decision
  - if inputs_overrides provided: counterfactual outcome
- **Side effects:** R3 — creates a replay record in Spherion + audit.
- **Guardrails:**
  - never affects live state
  - sandbox-only; no R4 calls
  - requires cosign from M-01 + M-02

#### G-03: `mums-incident-replay`

```yaml
---
id: mums-incident-replay
cluster: G
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-04 JournalAudit
owner_agent: MUMS-A-M-04-02 AuditChainSigner
requires_cosign_crews: []
min_operator_clearance: 1
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-incident-declare, mums-incident-close,
                 mums-replay-session, mums-trace]
fail_mode: continue
---
```

- **Purpose:** Walk through every decision/action during an incident.
- **Inputs:**
  - `incident_id`
  - `format`: `compact` | `matrix` | `pdf`
- **Outputs:**
  - full timeline
  - root-cause hypothesis (LLM-extracted)
  - decision points where veto/escalation was overridden or missed
  - audit-chain integrity check for incident window

---

### Cluster H — Risk Veto & Blast Radius

#### H-01: `mums-blast-radius`

```yaml
---
id: mums-blast-radius
cluster: H
side_effect_class: [R0_read_only, R1_analysis_compute]
owner_crew: MUMS-C-M-01 RiskPortfolio
owner_agent: MUMS-A-M-01-08 RiskReportDrafter
requires_cosign_crews: []
min_operator_clearance: 1
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-pause-execution, mums-resume-execution,
                 mums-risk-veto, mums-xcrew-add, mums-schedule]
fail_mode: escalate
---
```

- **Purpose:** Pre-flight blast-radius check before any risky action.
- **Inputs:**
  - `proposed_action`: one of:
    - `add_agent`, `remove_agent`, `fork_crew`, `modify_xcrew`
    - `enable_strategy`, `disable_strategy`
    - `change_risk_mode`, `override_veto`
    - `kill_switch`, `resume_execution`, `pause_execution`
  - `params`: action-specific
  - `format`: `compact` | `matrix`
- **Outputs:**
  - estimated P&L impact (1h / 24h / 7d)
  - estimated VaR change
  - estimated drawdown risk
  - affected strategies count
  - affected positions count
  - worst-case slippage estimate
  - **verdict**: `GREEN` | `YELLOW` | `RED`
  - recommended operator action
- **Side effects:** none (R0/R1).
- **Guardrails:**
  - mandatory before any R3/R5 action that touches the swarm
  - mandatory before `mums-resume-execution`
  - mandatory before `mums-promote-strategy`
- **Verdict semantics:**
  - GREEN: proceed, no extra cosign
  - YELLOW: proceed with RiskPortfolio cosign
  - RED: block, escalate Level 3+

#### H-02: `mums-risk-veto`

```yaml
---
id: mums-risk-veto
cluster: H
side_effect_class: [R5_admin_shell_or_system]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-07 HermesKillSwitchReceiver
requires_cosign_crews: [MUMS-C-M-01 RiskPortfolio, MUMS-C-M-02 ComplianceSecurity]
min_operator_clearance: 3
scheduleable: false
triggers: [chat, slash]
related_skills: [mums-blast-radius, mums-pause-execution,
                 mums-emergency-stop, mums-incident-declare]
fail_mode: critical
---
```

- **Purpose:** Operator override of a RiskPortfolio veto.
- **Inputs:**
  - `veto_id`
  - `decision_id`: the blocked decision
  - `co_sign`: literal `"OVERRIDE-VETO"` (operator must type)
  - `reason`: human-readable
  - `incident_id`: optional
  - `size_cap`: optional (downgrade position size)
  - `time_cap`: ISO timestamp (veto override expires)
- **Outputs:**
  - override record
  - new effective risk bounds
  - audit chain entry with both RiskPortfolio + ComplianceSecurity
    countersignatures
- **Side effects:** R5 — releases the blocked decision; appends audit.
- **Guardrails:**
  - clearance 3 only
  - operator + RiskPortfolio + ComplianceSecurity all cosign
  - override always has size/time cap
  - override expires automatically unless renewed
  - **cannot override a kill-switch** (kill-switch is absolute)

---

### Cluster I — Model Tier & Resource Budget

#### I-01: `mums-model-tier`

```yaml
---
id: mums-model-tier
cluster: I
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-04 HermesPlanTaskLauncher
requires_cosign_crews: []
min_operator_clearance: 1
scheduleable: false
triggers: [chat, slash]
related_skills: [mums-roster, mums-blast-radius, mums-llm-budget]
fail_mode: abort
---
```

- **Purpose:** Reassign model tier (`light`/`standard`/`heavy`) per agent.
- **Inputs:**
  - `agent_id` | `crew_id` | `bundle_id`
  - `target_tier`: `light` | `standard` | `heavy`
  - `reason`
- **Outputs:**
  - updated tier map
  - estimated cost change
  - estimated latency change
- **Side effects:** R3 — writes tier to agent metadata.
- **Guardrails:**
  - heavy tier requires `mums-llm-budget` check first
  - cannot raise more than 5 agents to `heavy` per day without clearance 2
  - all R4 + R5 agents must stay on `heavy` (validator enforces)

#### I-02: `mums-llm-budget`

```yaml
---
id: mums-llm-budget
cluster: I
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-12 HermesExternalOrchestrator
owner_agent: MUMS-A-M-12-05 HermesStateInspector
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-model-tier, mums-storage-budget]
fail_mode: escalate
---
```

- **Purpose:** LLM token + cost report.
- **Inputs:**
  - `since`: default 24h
  - `group_by`: `tier` | `agent` | `crew` | `model`
- **Outputs:**
  - tokens used / cost / per-agent breakdown
  - burn rate vs budget
  - projected end-of-month cost

#### I-03: `mums-storage-budget`

```yaml
---
id: mums-storage-budget
cluster: I
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-F-09 DataOps
owner_agent: MUMS-A-F-09-08 StorageBudgetReporter
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-llm-budget, mums-data-quality]
fail_mode: escalate
---
```

- **Purpose:** Storage budget vs usage across MinIO/Postgres/Elastic/Spherion.
- **Inputs:**
  - `scope`: `all` | `minio` | `postgres` | `elasticsearch` | `spherion`
- **Outputs:**
  - used GB / budget
  - growth rate
  - top consumers
  - projected exhaustion date
  - cold candidates
- **Failure modes:**
  - any source > 90% → Level 2

---

### Cluster J — Knowledge & Memory

#### J-01: `mums-knowledge-sync`

```yaml
---
id: mums-knowledge-sync
cluster: J
side_effect_class: [R3_state_write]
owner_crew: MUMS-C-M-05 MemoryCartographer
owner_agent: MUMS-A-M-05-01 GalaxyCurator
requires_cosign_crews: []
min_operator_clearance: 1
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-memory-recall, mums-roster]
fail_mode: escalate
---
```

- **Purpose:** Sync knowledge bases between Helge v1 (`knowledge-new/`)
  and MuM's agent metadata.
- **Inputs:**
  - `source`: file path or `all`
  - `target_agents`: optional list (default: all agents referencing KB)
  - `dry_run`: bool (default true)
- **Outputs:**
  - sync diff
  - unresolved references (KB not assigned to any agent)
  - KBs with no agents (orphans)
- **Side effects:** R3 — updates agent knowledge references.
- **Guardrails:**
  - dry-run by default
  - cannot delete a KB while ≥ 1 agent references it (warn only)

#### J-02: `mums-memory-recall`

```yaml
---
id: mums-memory-recall
cluster: J
side_effect_class: [R0_read_only]
owner_crew: MUMS-C-M-05 MemoryCartographer
owner_agent: MUMS-A-M-05-06 MarkdownVaultCurator
requires_cosign_crews: []
min_operator_clearance: 0
scheduleable: true
triggers: [chat, slash, cron]
related_skills: [mums-knowledge-sync, mums-trace]
fail_mode: continue
---
```

- **Purpose:** Recall from Spherion/Elastic/Postgres/MinIO across all
  memory corpora.
- **Inputs:**
  - `query`
  - `corpus`: `spherion` | `elastic` | `minio` | `postgres` | `all`
  - `mode`: `keyword` | `semantic` | `hybrid`
  - `top_k`: default 10
  - `filter`: optional agent_id / crew_id / time range
- **Outputs:**
  - ranked hits with provenance (source URL, timestamp, hash)
  - bubble graph links (Spherion)

---

### Cluster K — External-World Observation

#### K-01: `mums-market-condition` (alias for A-05)

Already defined under A-05. Listed here for cluster completeness.

#### K-02: `mums-world-event-watch`

```yaml
---
id: mums-world-event-watch
cluster: K
side_effect_class: [R0_read_only, R2_append_only]
owner_crew: MUMS-C-F-02 SentimentIntelligence
owner_agent: MUMS-A-F-02-09 CrossSourceSentimentFuser
requires_cosign_crews: []
min_operator_clearance: 1
scheduleable: true
triggers: [chat, slash, cron, rss_event]
related_skills: [mums-market-condition, mums-incident-declare,
                 mums-world-rss-watch]
fail_mode: escalate
---
```

- **Purpose:** Cross-source watch for macro/sentiment/geopolitical shocks.
- **Inputs:**
  - `sources`: `gdelt` | `reliefweb` | `aishub` | `fear-greed`
    | `google-trends` | `whales` | `all`
  - `window`
  - `severity_threshold`
- **Outputs:**
  - matched events
  - cross-source corroboration score
  - recommended escalation level
- **Side effects:** R2.

---

## 8. Skill Composition Patterns

Common multi-skill flows.

### 8.1 Morning routine (Quiet Operator)

```
[cron 08:30 Europe/Berlin]
  └─> mums-daily-digest
       ├─> mums-status
       ├─> mums-execution-health
       ├─> mums-market-condition
       └─> mums-data-quality
       ↓
       emit Matrix digest message
```

### 8.2 Strategy promotion flow

```
[operator types /mums-promote-strategy strategy_id=X]
  └─> mums-blast-radius (H-01)
  └─> mums-trace (A-02) for last 30 days
  └─> if GREEN: require cosign from M-01 + M-02
  └─> apply: strategy moves paper → live
  └─> emit mums-daily-digest flag "promoted"
```

### 8.3 Incident response flow

```
[trigger: Level ≥ 3 escalation OR operator chat]
  └─> mums-incident-declare (F-04)
       ├─> auto-create Matrix room
       ├─> auto-create Spherion galaxy
       └─> gather responders (assigned by skill)
  └─> if critical: mums-emergency-stop (F-03) auto-suggested
       └─> operator confirms with `MUM-STOP`
  └─> mums-incident-replay (G-03) for postmortem
  └─> mums-incident-close (F-05) with lessons learned
```

### 8.4 Bootstrap from zero

```
[operator types /mums-bootstrap-init template_set=mums-v0.1-megalodon apply=false]
  └─> mums-bootstrap-validate (D-02) — preview
  └─> operator reviews diff
  └─> operator types /mums-bootstrap-init apply=true
       └─> mums_initiation_kickoff runs
       └─> auto-triggers mums-bootstrap-migrate if Helge v1 present
       └─> schedules mums-daily-digest, mums-weekly-strategy,
              mums-monthly-postmortem
       └─> writes bootstrap report to report_room
```

### 8.5 Pause and resume

```
[operator types /mums-pause-execution scope=all co_sign="PAUSE-NOW"]
  └─> pause record written
  └─> ExecutionDesk halts new R4
  └─> open orders remain (NOT cancelled)
  └─> mums-incident-declare auto-suggested

[later]
  └─> operator types /mums-resume-execution co_sign="RESUME-RISKED"
       └─> mums-blast-radius (H-01) mandatory
       └─> cosign from M-06 + M-01 + M-02 required
       └─> resume with reduced risk_mode if blast-radius YELLOW
```

### 8.6 Kill switch recovery

```
[operator types /mums-emergency-stop co_sign="MUM-STOP" flatten=flat-now]
  └─> global kill-switch engaged
  └─> all open orders cancelled
  └─> all positions flattened (or reduce-only)
  └─> mums-incident-declare auto
  └─> mums-pause-execution implicit
  └─> recovery plan emitted

[later]
  └─> operator types /mums-resume-execution (see 8.5)
```

---

## 9. Cross-Skill Dependency Graph

```
A-01 mums-status  ───> A-02 mums-trace
              ├──> G-01 mums-audit-trail
              └──> E-04 mums-rhythm-summary

A-02 mums-trace   ───> G-01 mums-audit-trail
              └──> G-02 mums-replay-session

A-03 mums-execution-health ───> F-01 mums-pause-execution
                          └──> F-03 mums-emergency-stop

A-04 mums-data-quality ───> J-01 mums-knowledge-sync

A-05 mums-market-condition ───> E-01 mums-daily-digest

B-03 mums-xcrew-add ───> H-01 mums-blast-radius (mandatory)
                    └──> B-04 mums-xcrew-remove (cleanup)

C-01 mums-schedule ───> H-01 mums-blast-radius (if R4-touching)
                  └──> C-03 mums-schedule-pause
                  └──> C-04 mums-schedule-resume

D-01 mums-bootstrap-init ───> D-02 mums-bootstrap-validate
                          └──> D-03 mums-bootstrap-migrate

E-01 mums-daily-digest ───> A-01, A-03, A-04, A-05

E-02 mums-weekly-strategy ───> A-01, A-02, H-01

E-03 mums-monthly-postmortem ───> E-02, G-01, G-03

F-01 mums-pause-execution ───> F-02 mums-resume-execution
                           └──> F-04 mums-incident-declare

F-02 mums-resume-execution ───> H-01 mums-blast-radius (mandatory)
                            └──> F-04 mums-incident-declare

F-03 mums-emergency-stop ───> F-01 mums-pause-execution (implicit)
                          └──> F-04 mums-incident-declare (auto)

G-02 mums-replay-session ───> B-07 mums-fork-crew (sandbox)

H-01 mums-blast-radius ───> B-03, C-01, F-02, I-01
                       └──> J-02 (any state-changing action)

H-02 mums-risk-veto ───> F-03 mums-emergency-stop (cannot override)

I-01 mums-model-tier ───> I-02 mums-llm-budget (mandatory if raising)
```

---

## 10. Failure Modes & Recovery

| Failure                          | Detection                       | Recovery                                          |
|----------------------------------|---------------------------------|---------------------------------------------------|
| MCP server unreachable           | mums-status                     | mark affected crews degraded, no silent continue  |
| Broker API timeout               | mums-execution-health           | mums-pause-execution for that venue               |
| Audit chain integrity break      | mums-audit-trail                | auto-pause R4, escalate Level 4                   |
| Cron misfire                     | mums-rhythm-summary             | reschedule, escalate if persistent                |
| Operator co-sign mismatch        | F-01 / F-02 / F-03              | reject, log attempt                                |
| Spherion DB down                 | any bubble-touching skill       | fall back to Postgres log + escalate Level 3      |
| Matrix room closed               | mums-incident-declare           | auto-create replacement room                       |
| LLM provider down                | mums-llm-budget                 | auto-downgrade heavy → standard, escalate         |
| Vault / secrets unavailable      | any R4 call                     | hard-fail, no fallback                             |
| Hermes session crashed           | any skill                       | skill reschedules itself; mums-status shows down  |
| Time drift                       | mums-schedule                   | resync NTP, reschedule                             |
| Daylight-saving transition       | mums-schedule                   | hold for 1 hour, then resume                      |

---

## 11. Audit & Observability

Every skill emits to the audit chain with this baseline record:

```yaml
audit_entry:
  skill_id: <id>
  operator: <clearance-level or "system">
  args: <redacted>
  side_effect_class: <R0..R5>
  pre_state_hash: <sha256>
  post_state_hash: <sha256>
  cosigns: [<crew-id-list>]
  duration_ms: <int>
  result: success | partial | failed | rejected
  error: <if any, redacted>
  related_decision_id: <if any>
  related_incident_id: <if any>
```

R0 skills emit only `skill_id + operator + result`.
R3/R5 skills emit the full record.
All exports are redacted for `agent_shell`/`hermes_execute` arguments.

---

## 12. Migration from Hermes TUI Slash Commands

The MuM's skill sheets are designed to coexist with existing Hermes slash
commands. Mapping:

| Hermes slash        | MuM's skill                  | Notes                            |
|---------------------|------------------------------|----------------------------------|
| `/status`           | `mums-status`                | MuM's version is swarm-aware     |
| `/agents list`      | `mums-roster`                | includes tier + bundles          |
| `/trace`            | `mums-trace`                 | adds crew/veto context           |
| `/kill`             | `mums-emergency-stop`        | requires co-sign keyword         |
| `/pause`            | `mums-pause-execution`       | requires co-sign phrase          |
| `/resume`           | `mums-resume-execution`      | blast-radius mandatory           |
| `/schedule`         | `mums-schedule`              | tz + risk_mode required          |
| `/digest`           | `mums-daily-digest`          | persona-aware                    |
| `/weekly`           | `mums-weekly-strategy`       | includes promotion candidates    |
| `/incident`         | `mums-incident-declare`      | auto-creates Matrix room         |
| `/audit`            | `mums-audit-trail`           | redact-aware                     |

Legacy Hermes slash commands remain available but should be deprecated
once a MuM's equivalent exists and is tested.

---

## 13. Implementation Phases

The skills ship in 4 phases. Each phase ends with a hardening sweep.

### Phase 1 — Read-only surface

- A-01 mums-status
- A-02 mums-trace
- A-03 mums-execution-health
- A-04 mums-data-quality
- A-05 mums-market-condition
- A-06 mums-world-rss-watch
- B-01 mums-roster
- B-02 mums-xcrew-list
- B-05 mums-bundle-show
- B-06 mums-bundle-resolve
- E-04 mums-rhythm-summary
- G-01 mums-audit-trail
- I-02 mums-llm-budget
- I-03 mums-storage-budget
- J-02 mums-memory-recall

= 15 read-only skills. Operator can observe without touching anything.

### Phase 2 — Rhythm + reporting

- E-01 mums-daily-digest
- E-02 mums-weekly-strategy
- E-03 mums-monthly-postmortem
- C-01 mums-schedule (with paper-only default)
- C-03 mums-schedule-pause
- C-04 mums-schedule-resume
- F-04 mums-incident-declare
- F-05 mums-incident-close
- G-03 mums-incident-replay

= 9 rhythm/incident skills. Operator can run reports and declare incidents.

### Phase 3 — State changes

- B-03 mums-xcrew-add
- B-04 mums-xcrew-remove
- B-07 mums-fork-crew
- C-02 mums-trigger
- D-01 mums-bootstrap-init
- D-02 mums-bootstrap-validate
- D-03 mums-bootstrap-migrate
- G-02 mums-replay-session
- H-01 mums-blast-radius
- I-01 mums-model-tier
- J-01 mums-knowledge-sync

= 11 R3 skills. Operator can reshape the swarm (with cosign).

### Phase 4 — Kill switch & risk override

- F-01 mums-pause-execution
- F-02 mums-resume-execution
- F-03 mums-emergency-stop
- H-02 mums-risk-veto

= 4 R5 skills. Operator can stop/resume/override.

---

## 14. Verification Checklist

- [x] 30+ skill sheets defined across 10 clusters
- [x] All skills declare side-effect class (R0..R5)
- [x] All R3/R5 skills declare cosign requirements
- [x] No skill calls R4 directly; only swarm Tier-3 ExecutionDesk does
- [x] R5 skills (kill switch, override, pause) require operator co-sign
      keyword
- [x] Blast-radius check mandatory before any R3/R5 state change
- [x] Audit chain entries redacted for shell/admin arguments
- [x] Quiet-hours policy supports persona overrides
- [x] Escalation ladder (Level 0..5) defined
- [x] Operator discipline philosophy: no daily trade micromanagement
- [x] Decision boundaries table: who decides what
- [x] Cross-skill dependency graph
- [x] Failure mode recovery table
- [x] Migration path from Hermes TUI slash commands
- [x] 4-phase implementation rollout
- [x] 27-crew / 321-agent / 963-slot invariants inherited from roster
- [x] All 8 trading-mcp servers referenced via bundles
- [x] Initiation Master `MUMS-A-M-12-01` is `mums-schedule` owner
- [x] Kill-switch receiver `MUMS-A-M-12-06` is owner of F-01/F-02/F-03
- [x] Hermetic separation: Hermes never places an order; only Tier-3
      ExecutionDesk does, with cosign
