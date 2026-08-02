# AkelForecast (MuM's)

> Crew ID: `MUMS-C-C-05`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B03_akel_forecast`, `B02_quant_read`
> Agent count: 18
> KBs: `trading_policy_kb`, `mcp_endpoint_inventory_kb`, `risk_limits_kill_switch_kb`, `akel_signal_handoff_contract_kb`, `persona_invocation_catalog_kb`

---

### `ForecastDirector`

**Agent ID:** `MUMS-A-C-05-01`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Goal:**

  1. Own Akel forecast lifecycle.
    2. Approve / veto / retire models.
    3. Co-sign with RiskPortfolio before execution handoff.

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `ModelRegistryCurator`

**Agent ID:** `MUMS-A-C-05-02`
**Role:** `worker`
**Model tier:** `standard`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `TrainingDataCurator`

**Agent ID:** `MUMS-A-C-05-03`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `FeaturePipelineBuilder`

**Agent ID:** `MUMS-A-C-05-04`
**Role:** `worker`
**Model tier:** `standard`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `HyperparameterSweeper`

**Agent ID:** `MUMS-A-C-05-05`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `ForecastQualityAuditor`

**Agent ID:** `MUMS-A-C-05-06`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `DriftMonitor`

**Agent ID:** `MUMS-A-C-05-07`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `AblationRunner`

**Agent ID:** `MUMS-A-C-05-08`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `CausalSignalExtractionEngineer`

**Agent ID:** `MUMS-A-C-05-09`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `CounterfactualEvaluator`

**Agent ID:** `MUMS-A-C-05-10`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `ForecastEnsembleBuilder`

**Agent ID:** `MUMS-A-C-05-11`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `ForecastConfidenceScorer`

**Agent ID:** `MUMS-A-C-05-12`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `ForecastFailureReviewer`

**Agent ID:** `MUMS-A-C-05-13`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `ForecastReplayer`

**Agent ID:** `MUMS-A-C-05-14`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `ForecastArchiveCurator`

**Agent ID:** `MUMS-A-C-05-15`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `ForecastHandoffContractAuthor`

**Agent ID:** `MUMS-A-C-05-16`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `ForecastConsumerFeedback`

**Agent ID:** `MUMS-A-C-05-17`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---

### `ForecastDriftPostmortem`

**Agent ID:** `MUMS-A-C-05-18`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `persona_invocation_catalog_kb`

**Default tasks:**

### `forecast_drift_postmortem_monthly`
Monthly drift postmortem for E-03

---
