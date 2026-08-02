---
slug: hermes_skill_sheet_kb
title: "Hermes Skill Sheet KB (Index)"
version: 0.1.0
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-03 HermesSkillSheetOwner"
update_cadence: "rare"
audience: "operator, tier-3, initiation-master"
side_effect_class: "R0"
tags: ["mums", "hermes", "skill-sheets", "index"]
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_AGENT_ROSTER_PLAN.md
  - MUMS_HERMES_SKILL_SHEETS.md
---
# Hermes Skill Sheet KB (Index)

> Source: `MUMS_HERMES_SKILL_SHEETS.md` (full)
> Audience: Hermes operator + Initiation Master + all Tier-3 agents
> Owner crew: `MUMS-C-M-12 HermesExternalOrchestrator` (M-12-03 HermesSkillSheetOwner)
> Update cadence: only on skill deprecation or addition

## Purpose

Index of the 40 MuM's Hermes skill sheets. Each skill has its own KB
under `mums/hermes-skills/` with the full schema, inputs, outputs,
guardrails, and failure modes. This KB is the catalog.

## The 40 skills by cluster

### Cluster A — Status & Observation (6 skills)

- `mums_status_kb` — read-only swarm snapshot
- `mums_trace_kb` — decision trace through the swarm
- `mums_execution_health_kb` — broker/bot/Hummingbot liveness
- `mums_data_quality_kb` — feed freshness + completeness
- `mums_market_condition_kb` — current macro/regime snapshot
- `mums_world_rss_watch_kb` — live RSSHub feed watch

### Cluster B — Roster & Crew Management (7 skills)

- `mums_roster_kb` — show current 27-crew / 321-agent roster
- `mums_xcrew_list_kb` — list cross-crew activations
- `mums_xcrew_add_kb` — add cross-crew activation
- `mums_xcrew_remove_kb` — remove cross-crew activation
- `mums_bundle_show_kb` — show capability bundle
- `mums_bundle_resolve_kb` — resolve effective tool set
- `mums_fork_crew_kb` — A/B fork of a crew

### Cluster C — Schedule & Trigger Management (4 skills)

- `mums_schedule_kb` — create/update/delete scheduled tasks
- `mums_trigger_kb` — define event-based triggers
- `mums_schedule_pause_kb` — pause schedules
- `mums_schedule_resume_kb` — resume schedules

### Cluster D — Bootstrap, Validation, Migration (3 skills)

- `mums_bootstrap_init_kb` — invoke mums_initiation_kickoff
- `mums_bootstrap_validate_kb` — dry-run validator
- `mums_bootstrap_migrate_kb` — Helge v1 → MuM's migration

### Cluster E — Daily / Weekly / Monthly Rhythm (4 skills)

- `mums_daily_digest_kb` — morning brief
- `mums_weekly_strategy_kb` — weekly strategy review
- `mums_monthly_postmortem_kb` — monthly postmortem
- `mums_rhythm_summary_kb` — rhythm overview

### Cluster F — Pause, Kill Switch, Emergency Stop (5 skills)

- `mums_pause_execution_kb` — pause all R4
- `mums_resume_execution_kb` — resume after pause
- `mums_emergency_stop_kb` — full kill switch (R5)
- `mums_incident_declare_kb` — declare incident
- `mums_incident_close_kb` — close incident

### Cluster G — Audit, Replay, Trace (3 skills)

- `mums_audit_trail_kb` — search/filter/export audit chain
- `mums_replay_session_kb` — replay decision in sandbox
- `mums_incident_replay_kb` — replay incident timeline

### Cluster H — Risk Veto & Blast Radius (2 skills)

- `mums_blast_radius_kb` — pre-flight blast-radius check
- `mums_risk_veto_kb` — operator override of veto

### Cluster I — Model Tier & Resource Budget (3 skills)

- `mums_model_tier_kb` — reassign model tier
- `mums_llm_budget_kb` — LLM token + cost report
- `mums_storage_budget_kb` — storage budget vs usage

### Cluster J — Knowledge & Memory (2 skills)

- `mums_knowledge_sync_kb` — sync KBs
- `mums_memory_recall_kb` — recall from Spherion/Elastic/etc

### Cluster K — External-World Observation (1 skill)

- `mums_world_event_watch_kb` — cross-source macro/geo/sentiment shock

## Cluster total: 40 skills

- A: 6
- B: 7
- C: 4
- D: 3
- E: 4
- F: 5
- G: 3
- H: 2
- I: 3
- J: 2
- K: 1

## How to load a skill KB

When the operator types `/mums-<skill>` in Hermes:

1. Hermes loads `mums_<skill>_kb` from the KB layer.
2. The KB contains the full schema (inputs, outputs, guardrails).
3. Hermes validates inputs against the schema.
4. If R5 co-sign is required, Hermes prompts for the keyword.
5. If blast-radius is required, Hermes runs it first.
6. The skill executes against the swarm.

## How to invoke from the swarm

A Tier-3 agent can request a skill execution via:

```yaml
agent_request:
  skill_id: "mums-status"
  args: {scope: "swarm", since: "now-24h"}
  context: {agent_id: "MUMS-A-M-11-01", clearance: 0}
```

The HermesExternalOrchestrator (M-12) routes this to the appropriate
skill. R5 skills require the operator co-sign even if requested by the
swarm — the swarm can REQUEST, but only the operator can EXECUTE.

## See also

- `MUMS_HERMES_SKILL_SHEETS.md` — full skill sheets
- `mums/hermes-skills/mums_<skill>_kb.md` — individual skill KBs (40 files)
- `numerology_mums_kb` — 27/321/963 invariants
- `escalation_policy_kb` — how skill emissions get escalated