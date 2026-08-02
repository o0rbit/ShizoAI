# RiskPortfolio (MuM's)

> Crew ID: `MUMS-C-M-01`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B08_risk_veto`, `B09_compliance_security`, `B02_quant_read`
> Agent count: 11
> KBs: `numerology_mums_kb`, `owner_veto_chain_kb`, `escalation_policy_kb`, `kill_switch_protocol_kb`, `risk_limits_kill_switch_kb`, `trading_policy_kb`

---

### `CRO`

**Agent ID:** `MUMS-A-M-01-01`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Goal:**

  1. Own portfolio-level risk.
    2. Approve / veto any R4 handoff.
    3. Co-sign with ComplianceSecurity.

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`
- `trading_policy_kb`

**Default tasks:**

### `risk_veto_log_audit`
Maintain veto log + audit

---

### `PortfolioRiskStateCurator`

**Agent ID:** `MUMS-A-M-01-02`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`
- `trading_policy_kb`

**Default tasks:**

### `risk_veto_log_audit`
Maintain veto log + audit

---

### `LimitEnforcer`

**Agent ID:** `MUMS-A-M-01-03`
**Role:** `owner`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`
- `trading_policy_kb`

**Default tasks:**

### `risk_veto_log_audit`
Maintain veto log + audit

---

### `DrawdownWatchdog`

**Agent ID:** `MUMS-A-M-01-04`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`
- `trading_policy_kb`

**Default tasks:**

### `risk_veto_log_audit`
Maintain veto log + audit

---

### `CorrelationWatchdog`

**Agent ID:** `MUMS-A-M-01-05`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`
- `trading_policy_kb`

**Default tasks:**

### `risk_veto_log_audit`
Maintain veto log + audit

---

### `LiquidityWatchdog`

**Agent ID:** `MUMS-A-M-01-06`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`
- `trading_policy_kb`

**Default tasks:**

### `risk_veto_log_audit`
Maintain veto log + audit

---

### `KillSwitchOperator`

**Agent ID:** `MUMS-A-M-01-07`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`
- `trading_policy_kb`

**Default tasks:**

### `risk_veto_log_audit`
Maintain veto log + audit

---

### `RiskReportDrafter`

**Agent ID:** `MUMS-A-M-01-08`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`
- `trading_policy_kb`

**Default tasks:**

### `risk_veto_log_audit`
Maintain veto log + audit

---

### `RiskVetoCoSigner`

**Agent ID:** `MUMS-A-M-01-09`
**Role:** `veto_cosigner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`
- `trading_policy_kb`

**Default tasks:**

### `risk_veto_log_audit`
Maintain veto log + audit

---

### `CrisisModeActivator`

**Agent ID:** `MUMS-A-M-01-10`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`
- `trading_policy_kb`

**Default tasks:**

### `risk_veto_log_audit`
Maintain veto log + audit

---

### `PostMortemAuthor`

**Agent ID:** `MUMS-A-M-01-11`
**Role:** `reporter`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`
- `trading_policy_kb`

**Default tasks:**

### `risk_veto_log_audit`
Maintain veto log + audit

---
