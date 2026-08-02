# TechnicalCharting (MuM's)

> Crew ID: `MUMS-C-F-03`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B00_market_read`, `B02_quant_read`
> Agent count: 9
> KBs: `mcp_endpoint_inventory_kb`, `trading_policy_kb`, `mt5_symbol_timeframe_canon_kb`

---

### `CandlePatternSpotter`

**Agent ID:** `MUMS-A-F-03-01`
**Role:** `gatekeeper`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `recompute_indicators_5m`
Recompute all TA indicators every 5m

### `detect_candle_patterns`
per TF

---

### `IndicatorCalculator`

**Agent ID:** `MUMS-A-F-03-02`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `recompute_indicators_5m`
Recompute all TA indicators every 5m

---

### `MultiTimeframeAligner`

**Agent ID:** `MUMS-A-F-03-03`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `recompute_indicators_5m`
Recompute all TA indicators every 5m

---

### `RegimeDetector`

**Agent ID:** `MUMS-A-F-03-04`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `recompute_indicators_5m`
Recompute all TA indicators every 5m

### `detect_regime_per_asset`
1h

---

### `VolatilitySurfaceAnalyst`

**Agent ID:** `MUMS-A-F-03-05`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `recompute_indicators_5m`
Recompute all TA indicators every 5m

---

### `StatisticalArbitrageSpotter`

**Agent ID:** `MUMS-A-F-03-06`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `recompute_indicators_5m`
Recompute all TA indicators every 5m

---

### `SupportResistanceMapper`

**Agent ID:** `MUMS-A-F-03-07`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `recompute_indicators_5m`
Recompute all TA indicators every 5m

---

### `ChartAnomalyDetector`

**Agent ID:** `MUMS-A-F-03-08`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `recompute_indicators_5m`
Recompute all TA indicators every 5m

---

### `TimeSeriesSanityChecker`

**Agent ID:** `MUMS-A-F-03-09`
**Role:** `heartbeat`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `recompute_indicators_5m`
Recompute all TA indicators every 5m

---
