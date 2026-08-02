# OptionsQuant (MuM's)

> Crew ID: `MUMS-C-C-03`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B02_quant_read`, `B04_backtest_paper`
> Agent count: 18
> KBs: `trading_policy_kb`, `mcp_endpoint_inventory_kb`, `risk_limits_kill_switch_kb`, `mt5_symbol_timeframe_canon_kb`, `broker_venue_capabilities_kb`

---

### `OptionPricer`

**Agent ID:** `MUMS-A-C-03-01`
**Role:** `gatekeeper`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `GreeksCalculator`

**Agent ID:** `MUMS-A-C-03-02`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `VolatilitySurfaceBuilder`

**Agent ID:** `MUMS-A-C-03-03`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `ImpliedVolSurfaceFitter`

**Agent ID:** `MUMS-A-C-03-04`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `HistoricalVolCalibrator`

**Agent ID:** `MUMS-A-C-03-05`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `SkewKurtosisReader`

**Agent ID:** `MUMS-A-C-03-06`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `StrategyBuilder_Calls`

**Agent ID:** `MUMS-A-C-03-07`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `StrategyBuilder_Puts`

**Agent ID:** `MUMS-A-C-03-08`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `StrategyBuilder_Spreads`

**Agent ID:** `MUMS-A-C-03-09`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `EarningsIVCrushAnalyst`

**Agent ID:** `MUMS-A-C-03-10`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `DividendRiskAdjuster`

**Agent ID:** `MUMS-A-C-03-11`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `ExerciseAssignmentRiskReader`

**Agent ID:** `MUMS-A-C-03-12`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `PinRiskMapper`

**Agent ID:** `MUMS-A-C-03-13`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `EarlyAssignmentMonitor`

**Agent ID:** `MUMS-A-C-03-14`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `PositionGreeksAggregator`

**Agent ID:** `MUMS-A-C-03-15`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `HedgeConstructionEngineer`

**Agent ID:** `MUMS-A-C-03-16`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `VegaTailRiskAnalyst`

**Agent ID:** `MUMS-A-C-03-17`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---

### `OptionsStrategyReviewer`

**Agent ID:** `MUMS-A-C-03-18`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `options_weekly_review`
Weekly options strategy review

---
