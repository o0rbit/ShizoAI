# FundingLiquidityCrew (MuM's)

> Crew ID: `MUMS-C-C-11`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B02_quant_read, B04_backtest_paper, B07_execution_live`
> Agent count: 9
> KBs: `numerology_mums_kb`, `yield_farming_kb`, `workflow_lifecycle_kb`
> Re-distributed from: `M-08 StrategyLab`

---

### `WorkflowAuthor`

**Agent ID:** `MUMS-A-M-08-01`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `yield_farming_kb`
- `workflow_lifecycle_kb`

**Default tasks:**

### `workflowauthor_periodic`
WorkflowAuthor periodic task for FundingLiquidityCrew

---

### `WorkflowReplayOperator`

**Agent ID:** `MUMS-A-M-08-02`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `yield_farming_kb`
- `workflow_lifecycle_kb`

**Default tasks:**

### `workflowreplayoperator_periodic`
WorkflowReplayOperator periodic task for FundingLiquidityCrew

---

### `WorkflowRegressionTester`

**Agent ID:** `MUMS-A-M-08-03`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `yield_farming_kb`
- `workflow_lifecycle_kb`

**Default tasks:**

### `workflowregressiontester_periodic`
WorkflowRegressionTester periodic task for FundingLiquidityCrew

---

### `WorkflowPerformanceProfiler`

**Agent ID:** `MUMS-A-M-08-04`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `yield_farming_kb`
- `workflow_lifecycle_kb`

**Default tasks:**

### `workflowperformanceprofiler_periodic`
WorkflowPerformanceProfiler periodic task for FundingLiquidityCrew

---

### `WorkflowFailureInvestigator`

**Agent ID:** `MUMS-A-M-08-05`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `yield_farming_kb`
- `workflow_lifecycle_kb`

**Default tasks:**

### `workflowfailureinvestigator_periodic`
WorkflowFailureInvestigator periodic task for FundingLiquidityCrew

---

### `WorkflowVersionCurator`

**Agent ID:** `MUMS-A-M-08-06`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `yield_farming_kb`
- `workflow_lifecycle_kb`

**Default tasks:**

### `workflowversioncurator_periodic`
WorkflowVersionCurator periodic task for FundingLiquidityCrew

---

### `WorkflowLinkerToBacktest`

**Agent ID:** `MUMS-A-M-08-07`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `yield_farming_kb`
- `workflow_lifecycle_kb`

**Default tasks:**

### `workflowlinkertobacktest_periodic`
WorkflowLinkerToBacktest periodic task for FundingLiquidityCrew

---

### `WorkflowPromoterToExecution`

**Agent ID:** `MUMS-A-M-08-08`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `yield_farming_kb`
- `workflow_lifecycle_kb`

**Default tasks:**

### `workflowpromotertoexecution_periodic`
WorkflowPromoterToExecution periodic task for FundingLiquidityCrew

---

### `WorkflowDemoterFromExecution`

**Agent ID:** `MUMS-A-M-08-09`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `yield_farming_kb`
- `workflow_lifecycle_kb`

**Default tasks:**

### `workflowdemoterfromexecution_periodic`
WorkflowDemoterFromExecution periodic task for FundingLiquidityCrew

---

