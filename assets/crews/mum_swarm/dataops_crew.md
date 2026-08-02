# DataOps (MuM's)

> Crew ID: `MUMS-C-F-09`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B05_memory_read`, `B06_memory_write`
> Agent count: 9
> KBs: `mcp_endpoint_inventory_kb`, `trading_policy_kb`, `data_retention_audit_kb`

---

### `PostgresSchemaCustodian`

**Agent ID:** `MUMS-A-F-09-01`
**Role:** `owner`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `storage_hygiene_audit_weekly`
Weekly storage hygiene audit

---

### `SpherionGalaxyCurator`

**Agent ID:** `MUMS-A-F-09-02`
**Role:** `owner`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `storage_hygiene_audit_weekly`
Weekly storage hygiene audit

---

### `MinIOLifecycleManager`

**Agent ID:** `MUMS-A-F-09-03`
**Role:** `owner`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `storage_hygiene_audit_weekly`
Weekly storage hygiene audit

---

### `ElasticIndexHygienist`

**Agent ID:** `MUMS-A-F-09-04`
**Role:** `owner`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `storage_hygiene_audit_weekly`
Weekly storage hygiene audit

---

### `BackupVerifier`

**Agent ID:** `MUMS-A-F-09-05`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `storage_hygiene_audit_weekly`
Weekly storage hygiene audit

---

### `RetentionPolicyEnforcer`

**Agent ID:** `MUMS-A-F-09-06`
**Role:** `worker`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `storage_hygiene_audit_weekly`
Weekly storage hygiene audit

---

### `SnapshotScheduler`

**Agent ID:** `MUMS-A-F-09-07`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `storage_hygiene_audit_weekly`
Weekly storage hygiene audit

---

### `StorageBudgetReporter`

**Agent ID:** `MUMS-A-F-09-08`
**Role:** `reporter`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `storage_hygiene_audit_weekly`
Weekly storage hygiene audit

---

### `AuditLogRotator`

**Agent ID:** `MUMS-A-F-09-09`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `storage_hygiene_audit_weekly`
Weekly storage hygiene audit

---
