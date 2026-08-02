# BrokeringAdapterCrew (MuM's)

> Crew ID: `MUMS-C-M-17`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B07_execution_live, B10_cockpit_comm`
> Agent count: 5
> KBs: `numerology_mums_kb`, `broker_venue_capabilities_kb`, `adapter_health_kb`
> Re-distributed from: `M-06 ExecutionDesk`

---

### `BrokerOrderOperator`

**Agent ID:** `MUMS-A-M-06-03`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `adapter_health_kb`

**Default tasks:**

### `brokerorderoperator_periodic`
BrokerOrderOperator periodic task for BrokeringAdapterCrew

---

### `ExchangeAdapterCurator`

**Agent ID:** `MUMS-A-M-06-07`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `adapter_health_kb`

**Default tasks:**

### `exchangeadaptercurator_periodic`
ExchangeAdapterCurator periodic task for BrokeringAdapterCrew

---

### `ExecutionPostTradeReporter`

**Agent ID:** `MUMS-A-M-06-10`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `adapter_health_kb`

**Default tasks:**

### `executionposttradereporter_periodic`
ExecutionPostTradeReporter periodic task for BrokeringAdapterCrew

---

### `ExecutionFailureInvestigator`

**Agent ID:** `MUMS-A-M-06-11`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `adapter_health_kb`

**Default tasks:**

### `executionfailureinvestigator_periodic`
ExecutionFailureInvestigator periodic task for BrokeringAdapterCrew

---

### `AdapterPnLAttributor`

**Agent ID:** `MUMS-A-M-06-04`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `broker_venue_capabilities_kb`
- `adapter_health_kb`

**Default tasks:**

### `adapterpnlattributor_periodic`
AdapterPnLAttributor periodic task for BrokeringAdapterCrew

---

