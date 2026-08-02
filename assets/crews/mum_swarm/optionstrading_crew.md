# OptionsTradingCrew (MuM's)

> Crew ID: `MUMS-C-C-07`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B02_quant_read, B03_akel_forecast, B04_backtest_paper`
> Agent count: 9
> KBs: `numerology_mums_kb`, `options_pricing_kb`, `options_strategy_kb`
> Re-distributed from: `C-03 OptionsQuant`

---

### `OptionPricer`

**Agent ID:** `MUMS-A-C-03-01`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `options_pricing_kb`
- `options_strategy_kb`

**Default tasks:**

### `optionpricer_periodic`
OptionPricer periodic task for OptionsTradingCrew

---

### `GreeksCalculator`

**Agent ID:** `MUMS-A-C-03-02`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `options_pricing_kb`
- `options_strategy_kb`

**Default tasks:**

### `greekscalculator_periodic`
GreeksCalculator periodic task for OptionsTradingCrew

---

### `StrategyBuilder_Calls`

**Agent ID:** `MUMS-A-C-03-07`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `options_pricing_kb`
- `options_strategy_kb`

**Default tasks:**

### `strategybuilder_calls_periodic`
StrategyBuilder_Calls periodic task for OptionsTradingCrew

---

### `StrategyBuilder_Puts`

**Agent ID:** `MUMS-A-C-03-08`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `options_pricing_kb`
- `options_strategy_kb`

**Default tasks:**

### `strategybuilder_puts_periodic`
StrategyBuilder_Puts periodic task for OptionsTradingCrew

---

### `StrategyBuilder_Spreads`

**Agent ID:** `MUMS-A-C-03-09`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `options_pricing_kb`
- `options_strategy_kb`

**Default tasks:**

### `strategybuilder_spreads_periodic`
StrategyBuilder_Spreads periodic task for OptionsTradingCrew

---

### `VegaTailRiskAnalyst`

**Agent ID:** `MUMS-A-C-03-10`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `options_pricing_kb`
- `options_strategy_kb`

**Default tasks:**

### `vegatailriskanalyst_periodic`
VegaTailRiskAnalyst periodic task for OptionsTradingCrew

---

### `HedgeConstructionEngineer`

**Agent ID:** `MUMS-A-C-03-12`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `options_pricing_kb`
- `options_strategy_kb`

**Default tasks:**

### `hedgeconstructionengineer_periodic`
HedgeConstructionEngineer periodic task for OptionsTradingCrew

---

### `PositionGreeksAggregator`

**Agent ID:** `MUMS-A-C-03-13`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `options_pricing_kb`
- `options_strategy_kb`

**Default tasks:**

### `positiongreeksaggregator_periodic`
PositionGreeksAggregator periodic task for OptionsTradingCrew

---

### `OptionStrategyReviewer`

**Agent ID:** `MUMS-A-C-03-18`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `options_pricing_kb`
- `options_strategy_kb`

**Default tasks:**

### `optionstrategyreviewer_periodic`
OptionStrategyReviewer periodic task for OptionsTradingCrew

---

