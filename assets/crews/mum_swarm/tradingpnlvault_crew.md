# TradingPnLVault (MuM's)

> Crew ID: `MUMS-C-M-15`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B06_memory_write, B07_execution_live`
> Agent count: 5
> KBs: `numerology_mums_kb`, `audit_chain_kb`, `data_retention_audit_kb`
> Re-distributed from: `M-04 JournalAudit`

---

### `AuditChainIngestOperator`

**Agent ID:** `MUMS-A-M-04-01`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `audit_chain_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `auditchainingestoperator_periodic`
AuditChainIngestOperator periodic task for TradingPnLVault

---

### `AuditChainSigner`

**Agent ID:** `MUMS-A-M-04-02`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `audit_chain_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `auditchainsigner_periodic`
AuditChainSigner periodic task for TradingPnLVault

---

### `AuditChainIntegrityVerifier`

**Agent ID:** `MUMS-A-M-04-04`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `audit_chain_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `auditchainintegrityverifier_periodic`
AuditChainIntegrityVerifier periodic task for TradingPnLVault

---

### `AuditReportDrafter`

**Agent ID:** `MUMS-A-M-04-10`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `audit_chain_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `auditreportdrafter_periodic`
AuditReportDrafter periodic task for TradingPnLVault

---

### `AuditRetentionEnforcer`

**Agent ID:** `MUMS-A-M-04-11`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `audit_chain_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `auditretentionenforcer_periodic`
AuditRetentionEnforcer periodic task for TradingPnLVault

---

