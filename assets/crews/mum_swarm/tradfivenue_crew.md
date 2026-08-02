# TradFiVenueCrew (MuM's)

> Crew ID: `MUMS-C-F-11`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B00_market_read, B02_quant_read`
> Agent count: 9
> KBs: `numerology_mums_kb`, `mt5_symbol_timeframe_canon_kb`, `broker_venue_capabilities_kb`
> Re-distributed from: `F-05 ForexMacroResearch + F-09 DataOps`

---

### `MT5SymbolCurator`

**Agent ID:** `MUMS-A-F-05-05`
**Role:** `gatekeeper`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `mt5symbolcurator_periodic`
MT5SymbolCurator periodic task for TradFiVenueCrew

---

### `MT5PriceTape`

**Agent ID:** `MUMS-A-F-05-06`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `mt5pricetape_periodic`
MT5PriceTape periodic task for TradFiVenueCrew

---

### `MT5PositionMirror`

**Agent ID:** `MUMS-A-F-05-07`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `mt5positionmirror_periodic`
MT5PositionMirror periodic task for TradFiVenueCrew

---

### `MT5OrderMirror`

**Agent ID:** `MUMS-A-F-05-08`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `mt5ordermirror_periodic`
MT5OrderMirror periodic task for TradFiVenueCrew

---

### `MT5DealsHistorian`

**Agent ID:** `MUMS-A-F-05-09`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `mt5dealshistorian_periodic`
MT5DealsHistorian periodic task for TradFiVenueCrew

---

### `MT5BrokerAccount`

**Agent ID:** `MUMS-A-F-09-01`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `mt5brokeraccount_periodic`
MT5BrokerAccount periodic task for TradFiVenueCrew

---

### `TradFiAccountStateReader`

**Agent ID:** `MUMS-A-F-05-01`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `tradfiaccountstatereader_periodic`
TradFiAccountStateReader periodic task for TradFiVenueCrew

---

### `TradFiSymbolCatalog`

**Agent ID:** `MUMS-A-F-05-02`
**Role:** `worker`
**Model tier:** `light`

**Knowledge bases:**

- `numerology_mums_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `tradfisymbolcatalog_periodic`
TradFiSymbolCatalog periodic task for TradFiVenueCrew

---

### `TradFiExecutionMirror`

**Agent ID:** `MUMS-A-F-05-03`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `mt5_symbol_timeframe_canon_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `tradfiexecutionmirror_periodic`
TradFiExecutionMirror periodic task for TradFiVenueCrew

---

