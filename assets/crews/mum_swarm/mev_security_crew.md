# MEVSecurity (MuM's)

> Crew ID: `MUMS-C-M-03`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B09_compliance_security`
> Agent count: 11
> KBs: `numerology_mums_kb`, `owner_veto_chain_kb`, `escalation_policy_kb`, `kill_switch_protocol_kb`, `broker_venue_capabilities_kb`, `data_retention_audit_kb`

---

### `MempoolSandwichDetector`

**Agent ID:** `MUMS-A-M-03-01`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `mev_weekly_report`
Weekly MEV report for E-02

---

### `PrivateMempoolRouter`

**Agent ID:** `MUMS-A-M-03-02`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `mev_weekly_report`
Weekly MEV report for E-02

---

### `FrontRunningDetector`

**Agent ID:** `MUMS-A-M-03-03`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `mev_weekly_report`
Weekly MEV report for E-02

---

### `SlippagePreflightAuditor`

**Agent ID:** `MUMS-A-M-03-04`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `mev_weekly_report`
Weekly MEV report for E-02

---

### `OraclePriceConsistencyAuditor`

**Agent ID:** `MUMS-A-M-03-05`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `mev_weekly_report`
Weekly MEV report for E-02

---

### `BridgeSecurityPreflight`

**Agent ID:** `MUMS-A-M-03-06`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `mev_weekly_report`
Weekly MEV report for E-02

---

### `ContractApprovalAuditor`

**Agent ID:** `MUMS-A-M-03-07`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `mev_weekly_report`
Weekly MEV report for E-02

---

### `HoneypotDetector`

**Agent ID:** `MUMS-A-M-03-08`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `mev_weekly_report`
Weekly MEV report for E-02

---

### `TokenSecurityScanner`

**Agent ID:** `MUMS-A-M-03-09`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `mev_weekly_report`
Weekly MEV report for E-02

---

### `ReentrancyGuardAuditor`

**Agent ID:** `MUMS-A-M-03-10`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `mev_weekly_report`
Weekly MEV report for E-02

---

### `MEVReportDrafter`

**Agent ID:** `MUMS-A-M-03-11`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `broker_venue_capabilities_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `mev_weekly_report`
Weekly MEV report for E-02

---
