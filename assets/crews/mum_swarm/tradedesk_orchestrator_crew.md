# TradeDeskOrchestrator (MuM's)

> Crew ID: `MUMS-C-C-01`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B04_backtest_paper`, `B08_risk_veto`, `B09_compliance_security`, `B10_cockpit_comm`
> Agent count: 18
> KBs: `trading_policy_kb`, `mcp_endpoint_inventory_kb`, `risk_limits_kill_switch_kb`, `broker_venue_capabilities_kb`, `akel_signal_handoff_contract_kb`, `mt5_symbol_timeframe_canon_kb`, `numerology_mums_kb`, `owner_veto_chain_kb`

---

### `PolicyGatekeeper`

**Agent ID:** `MUMS-A-C-01-01`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Goal:**

  1. Validate every handoff candidate against `trading_policy_kb`.
    2. Produce PASS / VETO / REVISE.
    3. Co-sign with ComplianceSecurity before R4.

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `ForecastDirector`

**Agent ID:** `MUMS-A-C-01-02`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Goal:**

  1. Aggregate Akel + Quant + Sentiment forecasts.
    2. Produce ensemble forecast per asset with confidence interval.
    3. Decide whether to advance to Trade Intents.

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `HeadOfExecution`

**Agent ID:** `MUMS-A-C-01-03`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Goal:**

  1. Receive Trade Intents from Forecast Director.
    2. Apply risk + compliance co-sign.
    3. Hand off to ExecutionDesk (M-06).

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `TradeIntentsRouter`

**Agent ID:** `MUMS-A-C-01-04`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `VenueSelector`

**Agent ID:** `MUMS-A-C-01-05`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `SlippageEstimator`

**Agent ID:** `MUMS-A-C-01-06`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `OrderSizer`

**Agent ID:** `MUMS-A-C-01-07`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `CrossVenueArbScout`

**Agent ID:** `MUMS-A-C-01-08`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `TWAPOrchestrator`

**Agent ID:** `MUMS-A-C-01-09`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `VWAPOrchestrator`

**Agent ID:** `MUMS-A-C-01-10`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `FundingArbitrageScout`

**Agent ID:** `MUMS-A-C-01-11`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `PositionLifecycleManager`

**Agent ID:** `MUMS-A-C-01-12`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `SessionStateCurator`

**Agent ID:** `MUMS-A-C-01-13`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `HandoffToExecutionDesk`

**Agent ID:** `MUMS-A-C-01-14`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `PostTradeReporter`

**Agent ID:** `MUMS-A-C-01-15`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `HeartbeatOperator`

**Agent ID:** `MUMS-A-C-01-16`
**Role:** `heartbeat`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `DailyPostMortemDrafter`

**Agent ID:** `MUMS-A-C-01-17`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---

### `WeeklyStrategyReviewer`

**Agent ID:** `MUMS-A-C-01-18`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `broker_venue_capabilities_kb`
- `akel_signal_handoff_contract_kb`
- `mt5_symbol_timeframe_canon_kb`
- `numerology_mums_kb`
- `owner_veto_chain_kb`

**Default tasks:**

### `daily_post_mortem_draft`
Daily post-mortem draft for E-01 digest

---
