# DerivativesArbitrageCrew (MuM's)

> Crew ID: `MUMS-C-C-08`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B02_quant_read, B04_backtest_paper, B07_execution_live`
> Agent count: 9
> KBs: `numerology_mums_kb`, `owner_veto_chain_kb`, `arbitrage_strategy_kb`
> Re-distributed from: `C-01 TradeDeskOrchestrator + M-06 ExecutionDesk + C-04 StrategyBacktest + C-06 RiskModeling`

---

### `FundingArbitrageScout`

**Agent ID:** `MUMS-A-C-01-08`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `arbitrage_strategy_kb`

**Default tasks:**

### `fundingarbitragescout_periodic`
FundingArbitrageScout periodic task for DerivativesArbitrageCrew

---

### `CrossExchangeArbScout`

**Agent ID:** `MUMS-A-C-01-09`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `arbitrage_strategy_kb`

**Default tasks:**

### `crossexchangearbscout_periodic`
CrossExchangeArbScout periodic task for DerivativesArbitrageCrew

---

### `CrosschainArbScout`

**Agent ID:** `MUMS-A-C-01-10`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `arbitrage_strategy_kb`

**Default tasks:**

### `crosschainarbscout_periodic`
CrosschainArbScout periodic task for DerivativesArbitrageCrew

---

### `ArbitrageRiskAuditor`

**Agent ID:** `MUMS-A-C-06-12`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `arbitrage_strategy_kb`

**Default tasks:**

### `arbitrageriskauditor_periodic`
ArbitrageRiskAuditor periodic task for DerivativesArbitrageCrew

---

### `ArbitrageOrderSizer`

**Agent ID:** `MUMS-A-C-06-13`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `arbitrage_strategy_kb`

**Default tasks:**

### `arbitrageordersizer_periodic`
ArbitrageOrderSizer periodic task for DerivativesArbitrageCrew

---

### `ArbitragePnLAttributor`

**Agent ID:** `MUMS-A-C-04-04`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `arbitrage_strategy_kb`

**Default tasks:**

### `arbitragepnlattributor_periodic`
ArbitragePnLAttributor periodic task for DerivativesArbitrageCrew

---

### `ArbitrageCircuitWatchdog`

**Agent ID:** `MUMS-A-C-06-14`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `arbitrage_strategy_kb`

**Default tasks:**

### `arbitragecircuitwatchdog_periodic`
ArbitrageCircuitWatchdog periodic task for DerivativesArbitrageCrew

---

### `ArbitrageBridgeSecurityPreflight`

**Agent ID:** `MUMS-A-C-06-15`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `arbitrage_strategy_kb`

**Default tasks:**

### `arbitragebridgesecuritypreflight_periodic`
ArbitrageBridgeSecurityPreflight periodic task for DerivativesArbitrageCrew

---

### `ArbitrageDailyPostMortemDrafter`

**Agent ID:** `MUMS-A-C-04-15`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `owner_veto_chain_kb`
- `arbitrage_strategy_kb`

**Default tasks:**

### `arbitragedailypostmortemdrafter_periodic`
ArbitrageDailyPostMortemDrafter periodic task for DerivativesArbitrageCrew

---

