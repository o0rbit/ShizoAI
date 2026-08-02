# StrategyBacktest (MuM's)

> Crew ID: `MUMS-C-C-04`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B04_backtest_paper`, `B03_akel_forecast`
> Agent count: 18
> KBs: `trading_policy_kb`, `mcp_endpoint_inventory_kb`, `risk_limits_kill_switch_kb`, `akel_signal_handoff_contract_kb`, `crisis_news_taxonomy_kb`

---

### `StrategyDSLCompiler`

**Agent ID:** `MUMS-A-C-04-01`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `DataIngestCurator`

**Agent ID:** `MUMS-A-C-04-02`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `WalkForwardOperator`

**Agent ID:** `MUMS-A-C-04-03`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `CombinatorialPurgedCVOperator`

**Agent ID:** `MUMS-A-C-04-04`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `SlippageAndFeeModeler`

**Agent ID:** `MUMS-A-C-04-05`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `BenchmarkComparer`

**Agent ID:** `MUMS-A-C-04-06`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `DrawdownAuditor`

**Agent ID:** `MUMS-A-C-04-07`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `StrategyRobustnessReviewer`

**Agent ID:** `MUMS-A-C-04-08`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `OverfittingDetector`

**Agent ID:** `MUMS-A-C-04-09`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `RegimeConditionalAnalyst`

**Agent ID:** `MUMS-A-C-04-10`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `CapacityConstrainEstimatior`

**Agent ID:** `MUMS-A-C-04-11`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `StrategyLifecycleCurator`

**Agent ID:** `MUMS-A-C-04-12`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `StrategyRegressionTester`

**Agent ID:** `MUMS-A-C-04-13`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `BacktestReportBuilder`

**Agent ID:** `MUMS-A-C-04-14`
**Role:** `reporter`
**Model tier:** `standard`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `BacktestFailureInvestigator`

**Agent ID:** `MUMS-A-C-04-15`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `BacktestVersionCurator`

**Agent ID:** `MUMS-A-C-04-16`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `BacktestStorageCurator`

**Agent ID:** `MUMS-A-C-04-17`
**Role:** `worker`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---

### `BacktestHandOffToRisk`

**Agent ID:** `MUMS-A-C-04-18`
**Role:** `gatekeeper`
**Model tier:** `heavy`

**Knowledge bases:**

- `trading_policy_kb`
- `mcp_endpoint_inventory_kb`
- `risk_limits_kill_switch_kb`
- `akel_signal_handoff_contract_kb`
- `crisis_news_taxonomy_kb`

**Default tasks:**

### `backtest_weekly_summary`
Weekly backtest summary

---
