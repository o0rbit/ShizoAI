# JournalAudit (MuM's)

> Crew ID: `MUMS-C-M-04`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B06_memory_write`, `B10_cockpit_comm`
> Agent count: 11
> KBs: `numerology_mums_kb`, `owner_veto_chain_kb`, `audit_redaction_kb`, `data_retention_audit_kb`, `kill_switch_protocol_kb`

---

### `AuditChainIngestOperator`

**Agent ID:** `MUMS-A-M-04-01`
**Role:** `owner`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `audit_redaction_kb`
- `data_retention_audit_kb`
- `kill_switch_protocol_kb`

**Default tasks:**

### `audit_chain_integrity_continuous`
Continuous integrity verification

---

### `AuditChainSigner`

**Agent ID:** `MUMS-A-M-04-02`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `audit_redaction_kb`
- `data_retention_audit_kb`
- `kill_switch_protocol_kb`

**Default tasks:**

### `audit_chain_integrity_continuous`
Continuous integrity verification

---

### `ColdStorageCurator`

**Agent ID:** `MUMS-A-M-04-03`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `audit_redaction_kb`
- `data_retention_audit_kb`
- `kill_switch_protocol_kb`

**Default tasks:**

### `audit_chain_integrity_continuous`
Continuous integrity verification

---

### `AuditChainIntegrityVerifier`

**Agent ID:** `MUMS-A-M-04-04`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `audit_redaction_kb`
- `data_retention_audit_kb`
- `kill_switch_protocol_kb`

**Default tasks:**

### `audit_chain_integrity_continuous`
Continuous integrity verification

---

### `EvidenceHashChainAuditor`

**Agent ID:** `MUMS-A-M-04-05`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `audit_redaction_kb`
- `data_retention_audit_kb`
- `kill_switch_protocol_kb`

**Default tasks:**

### `audit_chain_integrity_continuous`
Continuous integrity verification

---

### `SnapshotRetentionCurator`

**Agent ID:** `MUMS-A-M-04-06`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `audit_redaction_kb`
- `data_retention_audit_kb`
- `kill_switch_protocol_kb`

**Default tasks:**

### `audit_chain_integrity_continuous`
Continuous integrity verification

---

### `AuditQueryBuilder`

**Agent ID:** `MUMS-A-M-04-07`
**Role:** `worker`
**Model tier:** `standard`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `audit_redaction_kb`
- `data_retention_audit_kb`
- `kill_switch_protocol_kb`

**Default tasks:**

### `audit_chain_integrity_continuous`
Continuous integrity verification

---

### `AuditExporter`

**Agent ID:** `MUMS-A-M-04-08`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `audit_redaction_kb`
- `data_retention_audit_kb`
- `kill_switch_protocol_kb`

**Default tasks:**

### `audit_chain_integrity_continuous`
Continuous integrity verification

---

### `AuditAnomalyDetective`

**Agent ID:** `MUMS-A-M-04-09`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `audit_redaction_kb`
- `data_retention_audit_kb`
- `kill_switch_protocol_kb`

**Default tasks:**

### `audit_chain_integrity_continuous`
Continuous integrity verification

---

### `AuditReportDrafter`

**Agent ID:** `MUMS-A-M-04-10`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `audit_redaction_kb`
- `data_retention_audit_kb`
- `kill_switch_protocol_kb`

**Default tasks:**

### `audit_chain_integrity_continuous`
Continuous integrity verification

---

### `AuditRetentionEnforcer`

**Agent ID:** `MUMS-A-M-04-11`
**Role:** `worker`
**Model tier:** `standard`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `audit_redaction_kb`
- `data_retention_audit_kb`
- `kill_switch_protocol_kb`

**Default tasks:**

### `audit_chain_integrity_continuous`
Continuous integrity verification

---
