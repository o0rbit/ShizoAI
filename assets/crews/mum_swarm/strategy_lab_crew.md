# StrategyLab (MuM's)

> Crew ID: `MUMS-C-M-08`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B04_backtest_paper`, `B03_akel_forecast`
> Agent count: 11
> KBs: `numerology_mums_kb`, `owner_veto_chain_kb`, `akel_signal_handoff_contract_kb`

---

### `NodeEditorCurator`

**Agent ID:** `MUMS-A-M-08-01`
**Role:** `owner`
**Model tier:** `standard`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `akel_signal_handoff_contract_kb`

**Default tasks:**

### `workflow_weekly_report`
Weekly workflow library report

---

### `WorkflowAuthor`

**Agent ID:** `MUMS-A-M-08-02`
**Role:** `worker`
**Model tier:** `standard`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `akel_signal_handoff_contract_kb`

**Default tasks:**

### `workflow_weekly_report`
Weekly workflow library report

---

### `WorkflowReplayOperator`

**Agent ID:** `MUMS-A-M-08-03`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `akel_signal_handoff_contract_kb`

**Default tasks:**

### `workflow_weekly_report`
Weekly workflow library report

---

### `WorkflowRegressionTester`

**Agent ID:** `MUMS-A-M-08-04`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `akel_signal_handoff_contract_kb`

**Default tasks:**

### `workflow_weekly_report`
Weekly workflow library report

---

### `WorkflowPerformanceProfiler`

**Agent ID:** `MUMS-A-M-08-05`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `akel_signal_handoff_contract_kb`

**Default tasks:**

### `workflow_weekly_report`
Weekly workflow library report

---

### `WorkflowFailureInvestigator`

**Agent ID:** `MUMS-A-M-08-06`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `akel_signal_handoff_contract_kb`

**Default tasks:**

### `workflow_weekly_report`
Weekly workflow library report

---

### `WorkflowVersionCurator`

**Agent ID:** `MUMS-A-M-08-07`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `akel_signal_handoff_contract_kb`

**Default tasks:**

### `workflow_weekly_report`
Weekly workflow library report

---

### `WorkflowLinkerToBacktest`

**Agent ID:** `MUMS-A-M-08-08`
**Role:** `worker`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `akel_signal_handoff_contract_kb`

**Default tasks:**

### `workflow_weekly_report`
Weekly workflow library report

---

### `WorkflowPromoterToExecution`

**Agent ID:** `MUMS-A-M-08-09`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `akel_signal_handoff_contract_kb`

**Default tasks:**

### `workflow_weekly_report`
Weekly workflow library report

---

### `WorkflowDemoterFromExecution`

**Agent ID:** `MUMS-A-M-08-10`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `akel_signal_handoff_contract_kb`

**Default tasks:**

### `workflow_weekly_report`
Weekly workflow library report

---

### `WorkflowReportDrafter`

**Agent ID:** `MUMS-A-M-08-11`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `akel_signal_handoff_contract_kb`

**Default tasks:**

### `workflow_weekly_report`
Weekly workflow library report

---
