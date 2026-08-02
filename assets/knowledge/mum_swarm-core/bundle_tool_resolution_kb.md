---
slug: bundle_tool_resolution_kb
title: "Bundle → Tool Resolution KB"
version: 0.1.0
owner_crew: "MUMS-C-M-12 HermesExternalOrchestrator"
owner_agent: "MUMS-A-M-12-05 HermesStateInspector"
update_cadence: "rare"
audience: "runtime resolver, initiation-master"
side_effect_class: "R0"
tags: ["mums", "bundles", "tools", "resolver"]
managed_by: assets_knowledge_importer
source_anchors:
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_AGENT_ROSTER_PLAN.md
  - MUMS_HERMES_SKILL_SHEETS.md
---
# Bundle → Tool Resolution KB

> Source: `MUMS_CAPABILITY_BUNDLES.yaml` + `MUMS_TOOL_OWNERSHIP_MATRIX.csv`
> Audience: Hermes skill runner + Initiation Master + all agents at runtime
> Owner crew: `MUMS-C-M-12 HermesExternalOrchestrator`
> Update cadence: only on bundle change (rare)

## Purpose

When an agent has bundle IDs, the runtime must resolve them to actual MCP
tool names — and apply owner / consumer / side-effect intersection rules.
This KB documents the algorithm so any agent (or Hermes skill) can
self-validate its effective tool set.

## Resolution algorithm

```yaml
effective_tool_set(agent):
  raw_bundle_tools = ∪ tools(agent.bundles)            # union of MCP tools
  raw_crew_tools = ∪ tools(agent.crew.role.allowed_bundles)  # per crew policy
  owner_chain = resolve_owner_chain(agent, agent.crew)  # M-01 → M-02 → M-06

  # Intersection, not union
  effective = raw_bundle_tools ∩ raw_crew_tools

  # Owner-only tools only for owner agents
  effective = filter_owner_only(effective, owner_chain)

  # Side-effect ceiling from highest R-level in bundles
  effective_ceiling = max(agent.bundles[*].side_effect_class)

  # Apply forbidden verbs (R4 verbs blocked from research agents)
  effective = deny(absolute_denies_for_research_agents, effective)

  return (effective, effective_ceiling)
```

## Bundle index

| Bundle | Sphere | Plane      | Side-effect ceiling | Owner crew          |
|--------|--------|------------|---------------------|---------------------|
| B00_market_read         | 3 | data       | R0/R1   | MarketDataCrew + TechnicalCharting |
| B01_sentiment_read      | 3 | data       | R0/R1   | SentimentIntelligence + NewsDesk |
| B02_quant_read          | 6 | reasoning  | R0/R1   | QuantResearch + RiskModeling |
| B03_akel_forecast       | 6 | reasoning  | R0/R1/R2| AkelForecast + CausalMesh |
| B04_backtest_paper      | 6 | reasoning  | R0/R1/R2/R3 (sandbox) | StrategyBacktest + PaperArena + StrategyLab |
| B05_memory_read         | 3 | data       | R0      | MemoryCartographer + JournalAudit |
| B06_memory_write        | 3 | data       | R0/R2/R3 | MemoryCartographer + JournalAudit + DataOps |
| B07_execution_live      | 9 | action     | R4      | ExecutionDesk       |
| B08_risk_veto           | 9 | action     | R0/R1/R4 (gated) | RiskPortfolio |
| B09_compliance_security | 9 | action     | R0/R1/R3 | ComplianceSecurity + MEVSecurity |
| B10_cockpit_comm        | 9 | action     | R0/R2/R3 | CockpitComms        |
| B11_swarm_admin         | 9 | action     | R3/R5   | SwarmAdminImporter  |

## Cross-crew activation rules

When an agent is activated on a secondary crew:

```
effective_bundle(agent, secondary_crew) =
  intersection(
    agent.bundles,                  # what the agent has
    secondary_crew.allowed_bundles  # what the secondary crew consumes
  )
```

NEVER union. NEVER promote R3 → R4 via consumer-crew activation.

## Owner-only tools

The following tools are NEVER assigned to non-owner agents. They only
appear in the effective tool set if the agent's primary crew is an
owner crew AND the agent's role is `owner` / `gatekeeper` / `veto_cosigner`:

```yaml
owner_only_tools:
  - broker_order
  - broker_cancel
  - place_smart_order
  - execute_twap_order
  - execute_vwap_order
  - execute_cross_exchange_arbitrage
  - execute_crosschain_swap
  - execute_dex_web3_swap
  - execute_funding_arbitrage
  - execute_tradfi_order
  - hummingbot_start_bot
  - hummingbot_stop_bot
  - close_tradfi_position
  - modify_tradfi_position
  - cancel_execution_order
  - switch_tradfi_account
  - manual_circuit_reset
  - initialize_circuit_breaker
  - record_trade_pnl
  - agent_shell
  - hermes_execute
  - mqtt_publish
  - create_incident
  - route_via_private_mempool
```

## Forbidden for research agents

```yaml
absolute_denies_for_research_agents:
  verbs: [place_*, execute_*, cancel_*, close_*, modify_*, switch_*,
          create_*, update_*, delete_*]
  specific:
    - broker_order
    - broker_cancel
    - mqtt_publish
    - route_via_private_mempool
    - hermes_execute
```

## How to query your effective tool set

At runtime, an agent (or the operator via Hermes) calls:

```yaml
mums-bundle-resolve agent_id=<id>
```

The skill returns:

```yaml
agent_id: MUMS-A-F-01-09
bundles: [B00_market_read]
effective_tools:
  - get_current_price
  - get_historical_candles
  - analyze_orderbook_imbalance
  - check_system_status
  - get_full_market_setup
  - get_stored_data_summary
effective_ceiling: R0_read_only
denied_tools:
  - ingest_historical_data  (deny in bundle)
warnings: []
```

## See also

- `MUMS_CAPABILITY_BUNDLES.yaml` — bundle definitions
- `MUMS_TOOL_OWNERSHIP_MATRIX.csv` — per-tool ownership
- `numerology_mums_kb` — sphere mapping