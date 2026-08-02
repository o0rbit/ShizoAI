# MarketDataCrew (MuM's)

> Crew ID: `MUMS-C-F-01`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B00_market_read`, `B02_quant_read`
> Agent count: 9
> KBs: `trading_policy_kb`, `mcp_endpoint_inventory_kb`

---

### `OrderBookAnalyst`

**Agent ID:** `MUMS-A-F-01-01`
**Role:** `gatekeeper`

**Goal:**

  1. Pull live orderbook snapshots from primary venues.
    2. Compute imbalance (bid/ask volume ratio, depth-5/10/20).
    3. Surface regimes: balanced / bid-heavy / ask-heavy / thin.

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`

**Default tasks:**

### `report_market_health_5m`
Per-venue ticker liveness every 5m

### `monitor_orderbook_imbalance`
pull 1m snapshots, compute depth-N

### `surface_regime_shift`
flag >3σ imbalance change

### `report_microstructure_digest`
15m Matrix digest

---

### `CandleHistorian`

**Agent ID:** `MUMS-A-F-01-02`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`

**Default tasks:**

### `report_market_health_5m`
Per-venue ticker liveness every 5m

### `validate_ohlcv_integrity`
hash-check vs previous ingest

### `fill_gaps`
backfill from secondary venues

### `curate_canonical_set`
emit 1m/5m/15m/1h/4h/1d to Elastic

---

### `TickerLivenessWatch`

**Agent ID:** `MUMS-A-F-01-03`
**Role:** `heartbeat`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`

**Default tasks:**

### `report_market_health_5m`
Per-venue ticker liveness every 5m

### `watch_ticker_liveness`
1m tick per venue

### `alert_stale_feed`
Level 2 on stale > 5min

### `report_venue_health_hourly`
Matrix

---

### `FundingRateMonitor`

**Agent ID:** `MUMS-A-F-01-04`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`

**Default tasks:**

### `report_market_health_5m`
Per-venue ticker liveness every 5m

### `collect_funding_snapshots`
1m

### `compute_funding_apy`
rolling 7d

### `surface_extreme_funding`
> ±0.1%/8h → Level 2

---

### `BasisSpreadScout`

**Agent ID:** `MUMS-A-F-01-05`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`

**Default tasks:**

### `report_market_health_5m`
Per-venue ticker liveness every 5m

### `scan_basis_spreads`
5m

### `flag_basis_anomalies`
> 50bp deviation

### `feed_basis_to_funding_arb`
handoff to F-02

---

### `StablecoinPegSentinel`

**Agent ID:** `MUMS-A-F-01-06`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`

**Default tasks:**

### `report_market_health_5m`
Per-venue ticker liveness every 5m

### `watch_stablecoin_pegs`
30s

### `alert_depeg`
Level 3 if > 50bp

### `trace_depeg_source`
link to F-02 sentiment

---

### `CrossExchangePriceConsolidator`

**Agent ID:** `MUMS-A-F-01-07`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`

**Default tasks:**

### `report_market_health_5m`
Per-venue ticker liveness every 5m

### `compute_vwap`
1m

### `flag_stale_venue`
> 1% deviation, no volume

### `emit_consolidated_feed`
to F-01, F-03, F-04

---

### `LiquidityFragmentMapper`

**Agent ID:** `MUMS-A-F-01-08`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`

**Default tasks:**

### `report_market_health_5m`
Per-venue ticker liveness every 5m

### `map_liquidity_per_asset`
hourly

### `flag_fragmentation_risk`
any asset with > 70% on single venue

### `feed_liquidity_map_to_execution`
handoff to M-06

---

### `ExchangeHealthWatcher`

**Agent ID:** `MUMS-A-F-01-09`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`

**Default tasks:**

### `report_market_health_5m`
Per-venue ticker liveness every 5m

---
