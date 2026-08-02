# TradingComplianceCrew (MuM's)

> Crew ID: `MUMS-C-M-21`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B09_compliance_security, B06_memory_write`
> Agent count: 5
> KBs: `numerology_mums_kb`, `compliance_kb`, `trading_compliance_kb`
> Re-distributed from: `M-03 MEVSecurity`

---

### `FrontRunningDetector`

**Agent ID:** `MUMS-A-M-03-03`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `compliance_kb`
- `trading_compliance_kb`

**Default tasks:**

### `frontrunningdetector_periodic`
FrontRunningDetector periodic task for TradingComplianceCrew

---

### `SlippagePreflightAuditor`

**Agent ID:** `MUMS-A-M-03-04`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `compliance_kb`
- `trading_compliance_kb`

**Default tasks:**

### `slippagepreflightauditor_periodic`
SlippagePreflightAuditor periodic task for TradingComplianceCrew

---

### `OraclePriceConsistencyAuditor`

**Agent ID:** `MUMS-A-M-03-05`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `compliance_kb`
- `trading_compliance_kb`

**Default tasks:**

### `oraclepriceconsistencyauditor_periodic`
OraclePriceConsistencyAuditor periodic task for TradingComplianceCrew

---

### `BridgeSecurityPreflight`

**Agent ID:** `MUMS-A-M-03-06`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `compliance_kb`
- `trading_compliance_kb`

**Default tasks:**

### `bridgesecuritypreflight_periodic`
BridgeSecurityPreflight periodic task for TradingComplianceCrew

---

### `ContractApprovalAuditor`

**Agent ID:** `MUMS-A-M-03-07`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `compliance_kb`
- `trading_compliance_kb`

**Default tasks:**

### `contractapprovalauditor_periodic`
ContractApprovalAuditor periodic task for TradingComplianceCrew

---

