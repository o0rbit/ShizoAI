---
slug: numerology_mums_kb
title: "MuM's Numerology KB"
version: 0.1.0
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-05 HermesStateInspector"
update_cadence: "rare"
audience: "all"
side_effect_class: "R0"
tags: ["mums", "philosophy", "numerology", "sphere-3-6-9"]
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_AGENT_ROSTER_PLAN.md
  - MUMS_HERMES_SKILL_SHEETS.md
---
# MuM's Numerology KB

> Source: `MUMS_AGENT_ROSTER_PLAN.md` §2 + `MUMS_CAPABILITY_BUNDLES.yaml` `numerology_model`
> Audience: all 321 agents + 40 Hermes skill sheets + MuM's Initiation Master
> Owner crew: `MUMS-C-M-12 HermesExternalOrchestrator`
> Update cadence: only on roster reshape (rare)

## Purpose

Single source of truth for the Tesla 3-6-9 numerology that anchors the
MuM's swarm. Every agent, crew, skill, and KB references these invariants.
If you change a number here, you must re-validate the entire swarm.

## The invariants

| Invariant         | Value | Meaning                                                  |
|-------------------|-------|----------------------------------------------------------|
| `super_crews`     | 27    | 9 Tier-1 + 6 Tier-2 + 12 Tier-3                          |
| `home_agents`     | 321   | 81 + 108 + 132                                           |
| `activation_slots`| 963   | 321 × 3 (max cross-crew activations per agent)           |
| `tier1_count`     | 81    | Foundation specialists                                   |
| `tier2_count`     | 108   | Cross-domain coordinators                                |
| `tier3_count`     | 132   | Meta-oversight, veto, audit, learning                    |

## Sphere meanings

| Sphere | Number | German label              | Function                          | Default side-effect |
|--------|--------|---------------------------|-----------------------------------|---------------------|
| 3      | 3      | Raum / structure          | Observe, search, ingest, sense    | R0_read_only        |
| 6      | 6      | Arbeit-Bewusstsein / work  | Forecast, simulate, decide        | R1/R2 simulation    |
| 9      | 9      | Natur-Zeit-Kausalität      | Act, change markets/state         | R3-R5 gated mutation|

## 963 reverse = 369

`963` reversed is `369`. This is the canonical Tesla resonance digit.
Every operator action must flow through the torus return:

```
observe (3) → reason (6) → act (9) → loop
```

If you find yourself short-circuiting the loop (e.g. acting without
observing, or observing without reasoning), stop and re-check.

## Crew tier mapping

- Tier-1 (9 crews × 9 agents = 81) = **Raum**
- Tier-2 (6 crews × 18 agents = 108) = **Arbeit-Bewusstsein**
- Tier-3 (12 crews × 11 agents = 132) = **Natur-Zeit-Kausalität**

## Per-crew ID contract

```yaml
crew_id_format: "MUMS-C-<TIER>-<NN>"  # TIER ∈ {F, C, M}
agent_id_format: "MUMS-A-<TIER>-<CREW>-<NN>"
```

`NN` is zero-padded. Crew IDs 01..09 / 01..06 / 01..12 per tier.
Agent IDs 01..09 / 01..18 / 01..11 per crew.

## Cross-crew activation math

```
max activations per agent = 3
total activation slots   = 321 × 3 = 963
average activations      = 3 (we want every agent maxed out)
```

If you see an agent with < 3 cross-crew activations, it is likely under-used.
If you see one with > 3, the validator must reject.

## Anti-patterns

- ❌ Adding a Tier-1 agent without a Tier-3 owner for its bundle.
- ❌ Setting an agent's tier to anything but F/C/M.
- ❌ Using 4+ tier layers (the swarm is exactly 3).
- ❌ Treating 27 / 321 / 963 as decoration; these are hard constraints.
- ❌ Forgetting the torus return — observing without acting is just noise.

## How to reference this KB

Every agent's `goal` block should reference at least one sphere. Example:

```yaml
goal: |
  1. Observe (sphere 3): ingest ticker feed.
  2. Reason (sphere 6): compute imbalance ratio.
  3. Act (sphere 9): emit report to M-06 ExecutionDesk.
```

## See also

- `MUMS_AGENT_ROSTER_PLAN.md` §2 — full numerology derivation
- `MUMS_CAPABILITY_BUNDLES.yaml` `numerology_model` — machine-readable contract
- `roster_invariants_kb` — operational rules that enforce this KB