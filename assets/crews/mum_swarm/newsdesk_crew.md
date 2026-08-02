# NewsDesk (MuM's)

> Crew ID: `MUMS-C-F-07`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B00_market_read`, `B01_sentiment_read`
> Agent count: 9
> KBs: `mcp_endpoint_inventory_kb`, `trading_policy_kb`, `crisis_news_taxonomy_kb`

---

### `RSSHubCurator`

**Agent ID:** `MUMS-A-F-07-01`
**Role:** `gatekeeper`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `news_corpus_dedup_hourly`
Deduplicate news corpus hourly

---

### `SearXNGSweepOperator`

**Agent ID:** `MUMS-A-F-07-02`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `news_corpus_dedup_hourly`
Deduplicate news corpus hourly

---

### `ElasticNewsQueryRunner`

**Agent ID:** `MUMS-A-F-07-03`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `news_corpus_dedup_hourly`
Deduplicate news corpus hourly

---

### `CrisisNewsClassifier`

**Agent ID:** `MUMS-A-F-07-04`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `news_corpus_dedup_hourly`
Deduplicate news corpus hourly

---

### `MultilingualNewsTranslator`

**Agent ID:** `MUMS-A-F-07-05`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `news_corpus_dedup_hourly`
Deduplicate news corpus hourly

---

### `FilingAndAnnouncementWatcher`

**Agent ID:** `MUMS-A-F-07-06`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `news_corpus_dedup_hourly`
Deduplicate news corpus hourly

---

### `RegulatorUpdateWatcher`

**Agent ID:** `MUMS-A-F-07-07`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `news_corpus_dedup_hourly`
Deduplicate news corpus hourly

---

### `PressReleaseCurator`

**Agent ID:** `MUMS-A-F-07-08`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `news_corpus_dedup_hourly`
Deduplicate news corpus hourly

---

### `NewsDeduplicatorLinker`

**Agent ID:** `MUMS-A-F-07-09`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `news_corpus_dedup_hourly`
Deduplicate news corpus hourly

---
