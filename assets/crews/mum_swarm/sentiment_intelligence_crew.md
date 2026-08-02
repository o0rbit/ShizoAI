# SentimentIntelligence (MuM's)

> Crew ID: `MUMS-C-F-02`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B01_sentiment_read`, `B00_market_read`
> Agent count: 9
> KBs: `mcp_endpoint_inventory_kb`, `trading_policy_kb`, `crisis_news_taxonomy_kb`

---

### `TwitterSentimentReader`

**Agent ID:** `MUMS-A-F-02-01`
**Role:** `gatekeeper`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_sentiment_digest_15m`
Cross-source sentiment digest every 15m

### `ingest_twitter_feed`
1m

### `score_sentiment`
finance-tuned model

### `flag_regime_shift`
1σ day-over-day

---

### `RedditSentimentReader`

**Agent ID:** `MUMS-A-F-02-02`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_sentiment_digest_15m`
Cross-source sentiment digest every 15m

---

### `NewsSentimentReader`

**Agent ID:** `MUMS-A-F-02-03`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_sentiment_digest_15m`
Cross-source sentiment digest every 15m

---

### `WhaleWalletWatcher`

**Agent ID:** `MUMS-A-F-02-04`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_sentiment_digest_15m`
Cross-source sentiment digest every 15m

### `track_whale_wallets`
1m

### `flag_large_transfer`
> $5M → Level 2

---

### `MempoolWhaleSpotter`

**Agent ID:** `MUMS-A-F-02-05`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_sentiment_digest_15m`
Cross-source sentiment digest every 15m

---

### `FearGreedCurator`

**Agent ID:** `MUMS-A-F-02-06`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_sentiment_digest_15m`
Cross-source sentiment digest every 15m

### `compute_fear_greed_composite`
hourly

### `flag_extreme_greed`
> 80 → "consider profit-taking"

### `report_daily_fg`
A-05 digest

---

### `GoogleTrendsScout`

**Agent ID:** `MUMS-A-F-02-07`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_sentiment_digest_15m`
Cross-source sentiment digest every 15m

---

### `GeopoliticalEventReader`

**Agent ID:** `MUMS-A-F-02-08`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_sentiment_digest_15m`
Cross-source sentiment digest every 15m

### `ingest_geopolitical_events`
15m

---

### `CrossSourceSentimentFuser`

**Agent ID:** `MUMS-A-F-02-09`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `emit_sentiment_digest_15m`
Cross-source sentiment digest every 15m

---
