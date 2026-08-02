# ForexMacroResearch (MuM's)

> Crew ID: `MUMS-C-F-05`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B00_market_read`, `B01_sentiment_read`
> Agent count: 9
> KBs: `mcp_endpoint_inventory_kb`, `trading_policy_kb`, `crisis_news_taxonomy_kb`, `mt5_symbol_timeframe_canon_kb`

---

### `CentralBankCalendarWatcher`

**Agent ID:** `MUMS-A-F-05-01`
**Role:** `heartbeat`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `emit_fx_macro_daily`
FX macro digest daily at 08:00

---

### `RatesCurveReader`

**Agent ID:** `MUMS-A-F-05-02`
**Role:** `gatekeeper`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `emit_fx_macro_daily`
FX macro digest daily at 08:00

---

### `CPI_PMI_CalendarReader`

**Agent ID:** `MUMS-A-F-05-03`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `emit_fx_macro_daily`
FX macro digest daily at 08:00

---

### `FXMacroNarrativeBuilder`

**Agent ID:** `MUMS-A-F-05-04`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `emit_fx_macro_daily`
FX macro digest daily at 08:00

---

### `SovereignSpreadMonitor`

**Agent ID:** `MUMS-A-F-05-05`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `emit_fx_macro_daily`
FX macro digest daily at 08:00

---

### `CommodityCorrelator`

**Agent ID:** `MUMS-A-F-05-06`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `emit_fx_macro_daily`
FX macro digest daily at 08:00

---

### `SafeHavenFlowTracker`

**Agent ID:** `MUMS-A-F-05-07`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `emit_fx_macro_daily`
FX macro digest daily at 08:00

---

### `MacroCalendarCurator`

**Agent ID:** `MUMS-A-F-05-08`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `emit_fx_macro_daily`
FX macro digest daily at 08:00

---

### `CrossCurrencyCarryMapper`

**Agent ID:** `MUMS-A-F-05-09`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `mt5_symbol_timeframe_canon_kb`

**Default tasks:**

### `emit_fx_macro_daily`
FX macro digest daily at 08:00

---
