# LiveTradingOrchestrator (MuM's)

> Crew ID: `MUMS-C-M-14`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B07_execution_live, B08_risk_veto`
> Agent count: 5
> KBs: `numerology_mums_kb`, `owner_veto_chain_kb`, `kill_switch_protocol_kb`, `risk_limits_kill_switch_kb`
> Re-distributed from: `M-01 RiskPortfolio`

---

### `CRO`

**Agent ID:** `MUMS-A-M-01-01`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`

**Default tasks:**

### `cro_periodic`
CRO periodic task for LiveTradingOrchestrator

---

### `KillSwitchOperator`

**Agent ID:** `MUMS-A-M-01-07`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`

**Default tasks:**

### `killswitchoperator_periodic`
KillSwitchOperator periodic task for LiveTradingOrchestrator

---

### `RiskVetoCoSigner`

**Agent ID:** `MUMS-A-M-01-09`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`

**Default tasks:**

### `riskvetocosigner_periodic`
RiskVetoCoSigner periodic task for LiveTradingOrchestrator

---

### `CrisisModeActivator`

**Agent ID:** `MUMS-A-M-01-10`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`

**Default tasks:**

### `crisismodeactivator_periodic`
CrisisModeActivator periodic task for LiveTradingOrchestrator

---

### `PostMortemAuthor`

**Agent ID:** `MUMS-A-M-01-11`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `kill_switch_protocol_kb`
- `risk_limits_kill_switch_kb`

**Default tasks:**

### `postmortemauthor_periodic`
PostMortemAuthor periodic task for LiveTradingOrchestrator

---

