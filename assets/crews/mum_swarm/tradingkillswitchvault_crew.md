# TradingKillSwitchVault (MuM's)

> Crew ID: `MUMS-C-M-18`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B07_execution_live, B09_compliance_security, B11_swarm_admin`
> Agent count: 5
> KBs: `numerology_mums_kb`, `kill_switch_protocol_kb`, `policy_version_kb`
> Re-distributed from: `M-02 ComplianceSecurity`

---

### `PolicyVersionCurator`

**Agent ID:** `MUMS-A-M-02-02`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `kill_switch_protocol_kb`
- `policy_version_kb`

**Default tasks:**

### `policyversioncurator_periodic`
PolicyVersionCurator periodic task for TradingKillSwitchVault

---

### `ApprovalChainAuditor`

**Agent ID:** `MUMS-A-M-02-04`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `kill_switch_protocol_kb`
- `policy_version_kb`

**Default tasks:**

### `approvalchainauditor_periodic`
ApprovalChainAuditor periodic task for TradingKillSwitchVault

---

### `IncidentPostureLead`

**Agent ID:** `MUMS-A-M-02-09`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `kill_switch_protocol_kb`
- `policy_version_kb`

**Default tasks:**

### `incidentposturelead_periodic`
IncidentPostureLead periodic task for TradingKillSwitchVault

---

### `RegulatoryChangeWatcher`

**Agent ID:** `MUMS-A-M-02-10`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `kill_switch_protocol_kb`
- `policy_version_kb`

**Default tasks:**

### `regulatorychangewatcher_periodic`
RegulatoryChangeWatcher periodic task for TradingKillSwitchVault

---

### `ComplianceReporter`

**Agent ID:** `MUMS-A-M-02-11`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `kill_switch_protocol_kb`
- `policy_version_kb`

**Default tasks:**

### `compliancereporter_periodic`
ComplianceReporter periodic task for TradingKillSwitchVault

---

