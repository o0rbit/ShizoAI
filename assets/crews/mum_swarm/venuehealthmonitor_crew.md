# VenueHealthMonitor (MuM's)

> Crew ID: `MUMS-C-M-16`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B00_market_read, B05_memory_read`
> Agent count: 5
> KBs: `numerology_mums_kb`, `broker_venue_capabilities_kb`, `venue_health_kb`
> Re-distributed from: `M-11 CockpitComms`

---

### `StatusHeartbeatOperator`

**Agent ID:** `MUMS-A-M-11-05`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_health_kb`

**Default tasks:**

### `statusheartbeatoperator_periodic`
StatusHeartbeatOperator periodic task for VenueHealthMonitor

---

### `AlertDispatcher`

**Agent ID:** `MUMS-A-M-11-06`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_health_kb`

**Default tasks:**

### `alertdispatcher_periodic`
AlertDispatcher periodic task for VenueHealthMonitor

---

### `IncidentCommsLead`

**Agent ID:** `MUMS-A-M-11-07`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_health_kb`

**Default tasks:**

### `incidentcommslead_periodic`
IncidentCommsLead periodic task for VenueHealthMonitor

---

### `DailyBriefingAuthor`

**Agent ID:** `MUMS-A-M-11-08`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_health_kb`

**Default tasks:**

### `dailybriefingauthor_periodic`
DailyBriefingAuthor periodic task for VenueHealthMonitor

---

### `WeeklyStrategyDigestAuthor`

**Agent ID:** `MUMS-A-M-11-09`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `venue_health_kb`

**Default tasks:**

### `weeklystrategydigestauthor_periodic`
WeeklyStrategyDigestAuthor periodic task for VenueHealthMonitor

---

