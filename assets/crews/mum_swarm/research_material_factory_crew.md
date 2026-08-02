# ResearchMaterialFactory (MuM's)

> Crew ID: `MUMS-C-F-08`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B05_memory_read`
> Agent count: 9
> KBs: `mcp_endpoint_inventory_kb`, `trading_policy_kb`, `data_retention_audit_kb`

---

### `BulkDownloadOperator`

**Agent ID:** `MUMS-A-F-08-01`
**Role:** `owner`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `research_material_lifecycle_daily`
Cold-tier migration daily at 02:00

---

### `ArchiveCompressor`

**Agent ID:** `MUMS-A-F-08-02`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `research_material_lifecycle_daily`
Cold-tier migration daily at 02:00

---

### `DocumentOCRExtractor`

**Agent ID:** `MUMS-A-F-08-03`
**Role:** `worker`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `research_material_lifecycle_daily`
Cold-tier migration daily at 02:00

---

### `ImageMetadataReader`

**Agent ID:** `MUMS-A-F-08-04`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `research_material_lifecycle_daily`
Cold-tier migration daily at 02:00

---

### `TableExtractor`

**Agent ID:** `MUMS-A-F-08-05`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `research_material_lifecycle_daily`
Cold-tier migration daily at 02:00

---

### `URLScopeGuardian`

**Agent ID:** `MUMS-A-F-08-06`
**Role:** `gatekeeper`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `research_material_lifecycle_daily`
Cold-tier migration daily at 02:00

---

### `LicenseComplianceLogger`

**Agent ID:** `MUMS-A-F-08-07`
**Role:** `worker`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `research_material_lifecycle_daily`
Cold-tier migration daily at 02:00

---

### `MinIOEvidenceStorer`

**Agent ID:** `MUMS-A-F-08-08`
**Role:** `owner`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `research_material_lifecycle_daily`
Cold-tier migration daily at 02:00

---

### `ElasticIndexerLinker`

**Agent ID:** `MUMS-A-F-08-09`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `mcp_endpoint_inventory_kb`
- `trading_policy_kb`
- `data_retention_audit_kb`

**Default tasks:**

### `research_material_lifecycle_daily`
Cold-tier migration daily at 02:00

---
