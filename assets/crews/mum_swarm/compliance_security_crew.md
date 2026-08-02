# ComplianceSecurity (MuM's)

> Crew ID: `MUMS-C-M-02`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B09_compliance_security`, `B06_memory_write`
> Agent count: 11
> KBs: `numerology_mums_kb`, `owner_veto_chain_kb`, `escalation_policy_kb`, `kill_switch_protocol_kb`, `data_retention_audit_kb`, `audit_redaction_kb`

---

### `CSO`

**Agent ID:** `MUMS-A-M-02-01`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `data_retention_audit_kb`
- `audit_redaction_kb`

**Default tasks:**

### `audit_chain_sign_24_7`
24/7 audit chain signing

---

### `PolicyVersionCurator`

**Agent ID:** `MUMS-A-M-02-02`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `data_retention_audit_kb`
- `audit_redaction_kb`

**Default tasks:**

### `audit_chain_sign_24_7`
24/7 audit chain signing

---

### `CredentialVaultCustodian`

**Agent ID:** `MUMS-A-M-02-03`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `data_retention_audit_kb`
- `audit_redaction_kb`

**Default tasks:**

### `audit_chain_sign_24_7`
24/7 audit chain signing

---

### `ApprovalChainAuditor`

**Agent ID:** `MUMS-A-M-02-04`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `data_retention_audit_kb`
- `audit_redaction_kb`

**Default tasks:**

### `audit_chain_sign_24_7`
24/7 audit chain signing

---

### `PermissionMatrixCurator`

**Agent ID:** `MUMS-A-M-02-05`
**Role:** `worker`
**Model tier:** `standard`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `data_retention_audit_kb`
- `audit_redaction_kb`

**Default tasks:**

### `audit_chain_sign_24_7`
24/7 audit chain signing

---

### `ApprovalWorkflowGatekeeper`

**Agent ID:** `MUMS-A-M-02-06`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `data_retention_audit_kb`
- `audit_redaction_kb`

**Default tasks:**

### `audit_chain_sign_24_7`
24/7 audit chain signing

---

### `TransactionPreflightAuditor`

**Agent ID:** `MUMS-A-M-02-07`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `data_retention_audit_kb`
- `audit_redaction_kb`

**Default tasks:**

### `audit_chain_sign_24_7`
24/7 audit chain signing

---

### `AuditChainSigner`

**Agent ID:** `MUMS-A-M-02-08`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `data_retention_audit_kb`
- `audit_redaction_kb`

**Default tasks:**

### `audit_chain_sign_24_7`
24/7 audit chain signing

---

### `IncidentPostureLead`

**Agent ID:** `MUMS-A-M-02-09`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `data_retention_audit_kb`
- `audit_redaction_kb`

**Default tasks:**

### `audit_chain_sign_24_7`
24/7 audit chain signing

---

### `RegulatoryChangeWatcher`

**Agent ID:** `MUMS-A-M-02-10`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `data_retention_audit_kb`
- `audit_redaction_kb`

**Default tasks:**

### `audit_chain_sign_24_7`
24/7 audit chain signing

---

### `ComplianceReporter`

**Agent ID:** `MUMS-A-M-02-11`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `escalation_policy_kb`
- `kill_switch_protocol_kb`
- `data_retention_audit_kb`
- `audit_redaction_kb`

**Default tasks:**

### `audit_chain_sign_24_7`
24/7 audit chain signing

---
