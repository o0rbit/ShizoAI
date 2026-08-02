# VenueRoutingCrew (MuM's)

> Crew ID: `MUMS-C-C-09`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B07_execution_live, B00_market_read`
> Agent count: 9
> KBs: `numerology_mums_kb`, `broker_venue_capabilities_kb`, `venue_routing_kb`
> Re-distributed from: `C-01 TradeDeskOrchestrator`

---

### `TradeIntentsRouter`

**Agent ID:** `MUMS-A-C-01-04`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_routing_kb`

**Default tasks:**

### `tradeintentsrouter_periodic`
TradeIntentsRouter periodic task for VenueRoutingCrew

---

### `VenueSelector`

**Agent ID:** `MUMS-A-C-01-05`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_routing_kb`

**Default tasks:**

### `venueselector_periodic`
VenueSelector periodic task for VenueRoutingCrew

---

### `OrderSizer`

**Agent ID:** `MUMS-A-C-01-06`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_routing_kb`

**Default tasks:**

### `ordersizer_periodic`
OrderSizer periodic task for VenueRoutingCrew

---

### `TWAPOrchestrator`

**Agent ID:** `MUMS-A-C-01-11`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_routing_kb`

**Default tasks:**

### `twaporchestrator_periodic`
TWAPOrchestrator periodic task for VenueRoutingCrew

---

### `VWAPOrchestrator`

**Agent ID:** `MUMS-A-C-01-12`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_routing_kb`

**Default tasks:**

### `vwaporchestrator_periodic`
VWAPOrchestrator periodic task for VenueRoutingCrew

---

### `PostTradeReporter`

**Agent ID:** `MUMS-A-C-01-13`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_routing_kb`

**Default tasks:**

### `posttradereporter_periodic`
PostTradeReporter periodic task for VenueRoutingCrew

---

### `SessionStateCurator`

**Agent ID:** `MUMS-A-C-01-15`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_routing_kb`

**Default tasks:**

### `sessionstatecurator_periodic`
SessionStateCurator periodic task for VenueRoutingCrew

---

### `PositionLifecycleManager`

**Agent ID:** `MUMS-A-C-01-16`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_routing_kb`

**Default tasks:**

### `positionlifecyclemanager_periodic`
PositionLifecycleManager periodic task for VenueRoutingCrew

---

### `HeartbeatOperator`

**Agent ID:** `MUMS-A-C-01-17`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_routing_kb`

**Default tasks:**

### `heartbeatoperator_periodic`
HeartbeatOperator periodic task for VenueRoutingCrew

---

