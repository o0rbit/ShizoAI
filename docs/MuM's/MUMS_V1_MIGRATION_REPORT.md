# Helge v1 → MuM's Migration Report

**Started:** 2026-07-11T01:34:15.026933+00:00
**Finished:** 2026-07-11T01:34:15.041881+00:00
**Mode:** APPLIED

## Summary

- v1 crews found: **11**
- v1 agents found: **31**
- crews migrated: **10**, partial: **0**, skipped: **1**
- agents migrated: **30**, split: **0**, skipped: **0**, rejected: **0**
- v1 KBs preserved: **9/9**
- new MuM's KBs added: **10**

## Invariants

- **crews_v1_count**: PASS (expected=11, actual=11)
- **agents_v1_count**: INFO (expected=~53, actual=31)
- **agents_migrated**: INFO (expected=?, actual=30)
- **agents_split**: PASS (expected=?, actual=0)
- **agents_rejected**: PASS (expected=?, actual=0)
- **kbs_v1_preserved**: PASS (expected=9, actual=9)

## Crew Mappings

### `akel_forecast_crew` → `AkelForecast`
- status: migrated
- v1 agents: 3
  - ✓ `ForecastDirector` → `MUMS-A-C-05-01` (gatekeeper, heavy)
  - ✓ `ModelRegistryCurator` → `MUMS-A-C-05-02` (worker, standard)
  - ✓ `ForecastQualityAuditor` → `MUMS-A-C-05-03` (worker, standard)

### `compliance_security_crew` → `ComplianceSecurity`
- status: migrated
- v1 agents: 3
  - ✓ `CSO` → `MUMS-A-M-02-01` (gatekeeper, heavy)
  - ✓ `AuditChainSigner` → `MUMS-A-M-02-02` (owner, heavy)
  - ✓ `ComplianceReporter` → `MUMS-A-M-02-03` (reporter, standard)

### `crypto_research_crew` → `CryptoResearch`
- status: migrated
- v1 agents: 4
  - ✓ `OnchainFlowScout` → `MUMS-A-F-04-01` (worker, light)
  - ✓ `TokenomicsReader` → `MUMS-A-F-04-02` (worker, light)
  - ✓ `ProtocolFundamentals` → `MUMS-A-F-04-03` (worker, light)
  - ✓ `SectorHeatmapBuilder` → `MUMS-A-F-04-04` (reporter, standard)

### `execution_desk_crew` → `ExecutionDesk`
- status: migrated
- v1 agents: 3
  - ✓ `LiveOrderRouter` → `MUMS-A-M-06-01` (owner, heavy)
  - ✓ `BrokerOrderOperator` → `MUMS-A-M-06-02` (owner, heavy)
  - ✓ `ExecutionLatencyMonitor` → `MUMS-A-M-06-03` (worker, standard)

### `forex_macro_research_crew` → `ForexMacroResearch`
- status: migrated
- v1 agents: 2
  - ✓ `RatesCurveReader` → `MUMS-A-F-05-01` (worker, light)
  - ✓ `MacroCalendarCurator` → `MUMS-A-F-05-02` (worker, light)

### `journal_audit_crew` → `JournalAudit`
- status: migrated
- v1 agents: 3
  - ✓ `AuditChainSigner` → `MUMS-A-M-04-01` (owner, heavy)
  - ✓ `ColdStorageCurator` → `MUMS-A-M-04-02` (owner, heavy)
  - ✓ `AuditReportDrafter` → `MUMS-A-M-04-03` (reporter, standard)

### `macro_research_crew` → `None`
- status: skipped
- v1 agents: 1
- reason: no v1→mums mapping

### `risk_portfolio_crew` → `RiskPortfolio`
- status: migrated
- v1 agents: 3
  - ✓ `CRO` → `MUMS-A-M-01-01` (gatekeeper, heavy)
  - ✓ `PortfolioRiskStateCurator` → `MUMS-A-M-01-02` (worker, standard)
  - ✓ `RiskReportDrafter` → `MUMS-A-M-01-03` (reporter, standard)

### `strategy_backtest_crew` → `StrategyBacktest`
- status: migrated
- v1 agents: 2
  - ✓ `BacktestDesigner` → `MUMS-A-C-04-01` (worker, standard)
  - ✓ `WalkForwardValidator` → `MUMS-A-C-04-02` (worker, standard)

### `technical_charting_crew` → `TechnicalCharting`
- status: migrated
- v1 agents: 2
  - ✓ `IndicatorCalculator` → `MUMS-A-F-03-01` (worker, light)
  - ✓ `RegimeDetector` → `MUMS-A-F-03-02` (worker, light)

### `tradedesk_orchestrator_crew` → `TradeDeskOrchestrator`
- status: migrated
- v1 agents: 5
  - ✓ `PolicyGatekeeper` → `MUMS-A-C-01-01` (gatekeeper, heavy)
  - ✓ `ForecastDirector` → `MUMS-A-C-01-02` (gatekeeper, heavy)
  - ✓ `HeadOfExecution` → `MUMS-A-C-01-03` (gatekeeper, heavy)
  - ✓ `TradeIntentsRouter` → `MUMS-A-C-01-04` (worker, standard)
  - ✓ `HeartbeatOperator` → `MUMS-A-C-01-05` (heartbeat, light)

## Notes

- No notes.
