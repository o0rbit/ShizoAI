# CryptoResearch (MuM's)

> Crew ID: `MUMS-C-F-04`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B00_market_read`, `B01_sentiment_read`, `B03_akel_forecast`
> Agent count: 9
> KBs: `mcp_endpoint_inventory_kb`, `trading_policy_kb`, `crisis_news_taxonomy_kb`, `persona_invocation_catalog_kb`

---

### `OnchainFlowScout`

**Agent ID:** `MUMS-A-F-04-01`
**Role:** `gatekeeper`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `refresh_tokenomics_daily`
Refresh tokenomics DB daily at 06:00

---

### `TokenomicsReader`

**Agent ID:** `MUMS-A-F-04-02`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `refresh_tokenomics_daily`
Refresh tokenomics DB daily at 06:00

---

### `ProtocolFundamentals`

**Agent ID:** `MUMS-A-F-04-03`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `refresh_tokenomics_daily`
Refresh tokenomics DB daily at 06:00

---

### `StablecoinDepegWatcher`

**Agent ID:** `MUMS-A-F-04-04`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `refresh_tokenomics_daily`
Refresh tokenomics DB daily at 06:00

---

### `BridgeActivityWatcher`

**Agent ID:** `MUMS-A-F-04-05`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `refresh_tokenomics_daily`
Refresh tokenomics DB daily at 06:00

---

### `DeFiLiquidityMapper`

**Agent ID:** `MUMS-A-F-04-06`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `refresh_tokenomics_daily`
Refresh tokenomics DB daily at 06:00

---

### `ValidatorHealthMonitor`

**Agent ID:** `MUMS-A-F-04-07`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `refresh_tokenomics_daily`
Refresh tokenomics DB daily at 06:00

---

### `TokenUnlockCalendarCurator`

**Agent ID:** `MUMS-A-F-04-08`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `refresh_tokenomics_daily`
Refresh tokenomics DB daily at 06:00

---

### `SectorHeatmapBuilder`

**Agent ID:** `MUMS-A-F-04-09`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `refresh_tokenomics_daily`
Refresh tokenomics DB daily at 06:00

### `build_sector_heatmap`
hourly

---
