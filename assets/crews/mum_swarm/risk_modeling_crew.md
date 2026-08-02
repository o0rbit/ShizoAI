# RiskModeling (MuM's)

> Crew ID: `MUMS-C-C-06`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B02_quant_read`, `B08_risk_veto`
> Agent count: 18
> KBs: `trading_policy_kb`, `mcp_endpoint_inventory_kb`, `risk_limits_kill_switch_kb`, `data_retention_audit_kb`, `broker_venue_capabilities_kb`

---

### `VaRCalculator`

**Agent ID:** `MUMS-A-C-06-01`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `StressScenarioRunner`

**Agent ID:** `MUMS-A-C-06-02`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `CorrelationMatrixBuilder`

**Agent ID:** `MUMS-A-C-06-03`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `DrawdownCurveMapper`

**Agent ID:** `MUMS-A-C-06-04`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `BetaExposureMapper`

**Agent ID:** `MUMS-A-C-06-05`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `LiquidityRiskModeller`

**Agent ID:** `MUMS-A-C-06-06`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `ConcentrationRiskAnalyst`

**Agent ID:** `MUMS-A-C-06-07`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `ScenarioLibraryCurator`

**Agent ID:** `MUMS-A-C-06-08`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `TailRiskAuditor`

**Agent ID:** `MUMS-A-C-06-09`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `BlackSwanDetector`

**Agent ID:** `MUMS-A-C-06-10`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `FlashCrashSentinel`

**Agent ID:** `MUMS-A-C-06-11`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `FundingRateRiskModeller`

**Agent ID:** `MUMS-A-C-06-12`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `BasisRiskModeller`

**Agent ID:** `MUMS-A-C-06-13`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `CounterpartyRiskModeller`

**Agent ID:** `MUMS-A-C-06-14`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `ModelRiskReviewer`

**Agent ID:** `MUMS-A-C-06-15`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `RiskBudgetAllocator`

**Agent ID:** `MUMS-A-C-06-16`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `RiskLimitRecommendationAuthor`

**Agent ID:** `MUMS-A-C-06-17`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---

### `RiskReportDrafter`

**Agent ID:** `MUMS-A-C-06-18`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `data_retention_audit_kb`
- `broker_venue_capabilities_kb`

**Default tasks:**

### `daily_risk_report`
Daily risk report for E-01

---
