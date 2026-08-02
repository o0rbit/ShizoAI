---
slug: risk_limits_kill_switch_kb
title: "Risk Limits Kill Switch Kb"
version: 0.1.0
owner_crew: "M-18 TradingKillSwitchVault"
owner_agent: "(TBD by roster validator)"
update_cadence: "rare"
audience: "trading-ops"
side_effect_class: "R0"
tags: ["mums", "trading-ops", "trading"]
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_AGENT_ROSTER_PLAN.md
---

# Risk Limits Kill Switch Kb

> Auto-generated stub for v0.2-megalodon-45 expansion (2026-07-26).

## Purpose

Risk limits that trigger kill switch: position limits, drawdown, correlation, exposure.

## Scope

This KB supports the v0.2-megalodon-45 trading sub-plane expansion. It is
referenced by one or more of the 18 new crews (F-10, F-11, F-12, C-07..C-12,
M-13..M-21) and is loaded into the `knowledge` table via
`mums_kb_sync.py` at bootstrap.

## Source / Provenance

- Created: 2026-07-26 (TODO_MUMS_45_PERFECTION.md §1.2)
- Owner: M-18 TradingKillSwitchVault
- v0.2 expansion (45 crews, 321 agents unchanged, 963 activation slots unchanged)

## TODO

Replace this stub with real content. The slug is referenced from the
relevant crew templates — removing the slug will break KB-coverage
invariants in `mums_initiation_kickoff`.
