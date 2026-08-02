# ExecutionDesk (MuM's)

> Crew ID: `MUMS-C-M-06`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B07_execution_live`
> Agent count: 11
> KBs: `numerology_mums_kb`, `owner_veto_chain_kb`, `kill_switch_protocol_kb`, `broker_venue_capabilities_kb`, `mt5_symbol_timeframe_canon_kb`, `data_retention_audit_kb`

---

### `HeadOfExecution`

**Agent ID:** `MUMS-A-M-06-01`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `mt5_symbol_timeframe_canon_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `execution_latency_monitor_continuous`
Continuous execution latency monitor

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
- `mt5_symbol_timeframe_canon_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `execution_latency_monitor_continuous`
Continuous execution latency monitor

---

### `BrokerOrderOperator`

**Agent ID:** `MUMS-A-M-06-03`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `mt5_symbol_timeframe_canon_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `execution_latency_monitor_continuous`
Continuous execution latency monitor

---

### `HummingbotOperator`

**Agent ID:** `MUMS-A-M-06-04`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `mt5_symbol_timeframe_canon_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `execution_latency_monitor_continuous`
Continuous execution latency monitor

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
- `mt5_symbol_timeframe_canon_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `execution_latency_monitor_continuous`
Continuous execution latency monitor

---

### `AlpacaOrderOperator`

**Agent ID:** `MUMS-A-M-06-06`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `mt5_symbol_timeframe_canon_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `execution_latency_monitor_continuous`
Continuous execution latency monitor

---

### `IBKROrderOperator`

**Agent ID:** `MUMS-A-M-06-07`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `mt5_symbol_timeframe_canon_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `execution_latency_monitor_continuous`
Continuous execution latency monitor

---

### `ExchangeAdapterCurator`

**Agent ID:** `MUMS-A-M-06-08`
**Role:** `owner`
**Model tier:** `standard`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `mt5_symbol_timeframe_canon_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `execution_latency_monitor_continuous`
Continuous execution latency monitor

---

### `ExecutionLatencyMonitor`

**Agent ID:** `MUMS-A-M-06-09`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `mt5_symbol_timeframe_canon_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `execution_latency_monitor_continuous`
Continuous execution latency monitor

---

### `ExecutionPostTradeReporter`

**Agent ID:** `MUMS-A-M-06-10`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `mt5_symbol_timeframe_canon_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `execution_latency_monitor_continuous`
Continuous execution latency monitor

---

### `ExecutionFailureInvestigator`

**Agent ID:** `MUMS-A-M-06-11`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `mt5_symbol_timeframe_canon_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `execution_latency_monitor_continuous`
Continuous execution latency monitor

---
