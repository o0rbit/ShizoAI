# AdvancedExecutionDesk (MuM's)

> Crew ID: `MUMS-C-M-13`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B07_execution_live, B04_backtest_paper`
> Agent count: 5
> KBs: `numerology_mums_kb`, `owner_veto_chain_kb`, `kill_switch_protocol_kb`, `broker_venue_capabilities_kb`
> Re-distributed from: `M-06 ExecutionDesk`

---

### `HeadOfAdvancedExecution`

**Agent ID:** `MUMS-A-M-06-01`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `headofadvancedexecution_periodic`
HeadOfAdvancedExecution periodic task for AdvancedExecutionDesk

---

### `LiveOrderRouter`

**Agent ID:** `MUMS-A-M-06-02`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `liveorderrouter_periodic`
LiveOrderRouter periodic task for AdvancedExecutionDesk

---

### `MT5OrderOperator`

**Agent ID:** `MUMS-A-M-06-05`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `mt5orderoperator_periodic`
MT5OrderOperator periodic task for AdvancedExecutionDesk

---

### `HummingbotOperator`

**Agent ID:** `MUMS-A-M-06-06`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `hummingbotoperator_periodic`
HummingbotOperator periodic task for AdvancedExecutionDesk

---

### `ExecutionLatencyMonitor`

**Agent ID:** `MUMS-A-M-06-09`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `executionlatencymonitor_periodic`
ExecutionLatencyMonitor periodic task for AdvancedExecutionDesk

---

