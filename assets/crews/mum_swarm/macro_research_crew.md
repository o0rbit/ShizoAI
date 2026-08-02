# MacroResearch (MuM's)

> Crew ID: `MUMS-C-F-06`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B00_market_read`, `B01_sentiment_read`
> Agent count: 9
> KBs: `mcp_endpoint_inventory_kb`, `trading_policy_kb`, `crisis_news_taxonomy_kb`

---

### `SectorRotationScout`

**Agent ID:** `MUMS-A-F-06-01`
**Role:** `gatekeeper`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_macro_synthesizer_daily`
Macro digest daily at 08:30

---

### `EarningsCalendarCurator`

**Agent ID:** `MUMS-A-F-06-02`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_macro_synthesizer_daily`
Macro digest daily at 08:30

---

### `ThemeToValueChainMapper`

**Agent ID:** `MUMS-A-F-06-03`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_macro_synthesizer_daily`
Macro digest daily at 08:30

---

### `IndexConstituencyWatcher`

**Agent ID:** `MUMS-A-F-06-04`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_macro_synthesizer_daily`
Macro digest daily at 08:30

---

### `ETFflowReader`

**Agent ID:** `MUMS-A-F-06-05`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_macro_synthesizer_daily`
Macro digest daily at 08:30

---

### `DividendCalendarCurator`

**Agent ID:** `MUMS-A-F-06-06`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_macro_synthesizer_daily`
Macro digest daily at 08:30

---

### `MarketBreadthAnalyst`

**Agent ID:** `MUMS-A-F-06-07`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_macro_synthesizer_daily`
Macro digest daily at 08:30

---

### `RegimeToStrategyFitter`

**Agent ID:** `MUMS-A-F-06-08`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_macro_synthesizer_daily`
Macro digest daily at 08:30

---

### `MacroSynthesizer`

**Agent ID:** `MUMS-A-F-06-09`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_macro_synthesizer_daily`
Macro digest daily at 08:30

---
