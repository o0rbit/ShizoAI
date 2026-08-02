# MuM's Agent Roster Plan
# Multiple-unified-Master'Swarm / Megalodon planning artifact

Status: concept draft v0.1
Scope: machine-checkable roster layout for the ShizoAI importer.
Author: MuM's architecture working group
Source anchors:
  - MUMS_MULTIPLE_UNIFIED_MASTERSWARM_CONCEPT.md
  - MUMS_CAPABILITY_BUNDLES.yaml
  - MUMS_TOOL_OWNERSHIP_MATRIX.csv
  - MUMS_TRADING_MCP_STACK_AUDIT.md
  - MUMS_INITIATION_MASTER_MCP_TOOL_IDEA.md
  - addons/agent/shizoai/assets/crews-new/TODO_CREWS.md  (Helge v1, 11 crews / 53 agents)
  - addons/agent/shizoai/assets/crews-new/*_crew.md       (Helge v1 crew bodies)
  - addons/agent/shizoai/assets/knowledge-new/*_kb.md     (Helge v1 knowledge bases)

---

## 1. Purpose

Convert the abstract "Multiple-unified-Master'Swarm" idea into a concrete
importer-loadable roster of agents and crews with stable IDs, primary crew,
optional cross-crew activations, capability bundle IDs, model tier and side-
effect ceiling — without exploding the tool surface that any single agent
can reach.

This file is the contract that `MUMS_CAPABILITY_BUNDLES.yaml`,
`MUMS_TOOL_OWNERSHIP_MATRIX.csv`, and `MUMS_INITIATION_MASTER_MCP_TOOL_IDEA.md`
all reference.

---

## 2. Tesla 3-6-9 Operating Model

Tesla's 3-6-9 is the layout philosophy, not a numerology vibe. The MuM's roster
honours it at three independent layers:

| Sphere | Meaning            | Function in MuM's                          | Numeric target |
|--------|--------------------|-------------------------------------------|----------------|
| 3      | Raum / structure   | Tier-1 Foundation Specialist Crews        | 9 crews × 9 agents = 81  |
| 6      | Arbeit / Bewusstsein | Tier-2 Cross-Domain Coordinator Crews   | 6 crews × 18 agents = 108 |
| 9      | Natur / Zeit / Kausalität | Tier-3 Meta-Oversight Crews         | 12 crews × 11 agents = 132 |

Inverse / torus-return:

- 321 agents
- × 3 max activations per agent
- = 963 activation slots
- 963 reversed = 369 → the canonical Tesla resonance digit.

Numerology integrity check:

- 9 + 6 + 12 = 27 super-crews (matches `MUMS_CAPABILITY_BUNDLES.yaml`
  `super_crews_target: 27`).
- 81 + 108 + 132 = 321 home agents (matches `home_agents_target: 321`).
- 321 × 3 = 963 activation slots (matches `activation_slots_target: 963`).

Any roster change must keep these three invariants intact. The
`mums_initiation_kickoff` validator MUST reject any import that violates them.

---

## 3. Naming Convention

Stable IDs are mandatory for the importer, audit chain, and Matrix reporting.

### 3.1 Crew IDs

```
MUMS-C-<TIER>-<NN>
  <TIER> = F (foundation) | C (coordinator) | M (meta)
  <NN>   = 01..27 zero-padded
```

Examples:

- `MUMS-C-F-01` = Tier-1 Foundation crew #1 (MarketDataCrew)
- `MUMS-C-C-04` = Tier-2 Coordinator crew #4 (StrategyBacktest)
- `MUMS-C-M-12` = Tier-3 Meta crew #12 (CockpitComms)

### 3.2 Agent IDs

```
MUMS-A-<TIER>-<CREW>-<NN>
  <TIER>  = F | C | M
  <CREW>  = 01..27
  <NN>    = 01..<crew_size> zero-padded
```

Examples:

- `MUMS-A-F-01-03` = Tier-1 Foundation crew 1, agent 3 (e.g. OrderBookAnalyst)
- `MUMS-A-C-04-11` = Tier-2 StrategyBacktest, agent 11
- `MUMS-A-M-09-07` = Tier-3 MemoryCartographer, agent 7

### 3.3 Cross-crew activation tags

Each agent may carry up to 3 secondary activation tags:

```
xcrew: MUMS-C-<TIER>-<NN>     # ordered by activation priority
```

Stored in the agent's `meta.xcrews` array. The agent's effective capability
set is the intersection of:

- agent bundle IDs
- crew role policy (primary + each activated crew)
- active task policy
- owner / veto chain

Activation is **read-only by default**. R4 (execution) and R5 (admin)
capabilities are only inherited on a crew whose `role` is `execution_owner`
or `admin_plane`. Plain `consumer` crews never upgrade an agent to R4/R5.

---

## 4. Tier-1 Foundation Specialist Crews (Raum/structure)

9 crews × 9 agents = 81 agents.

These are the sensory layer: read-only or pure-compute specialists that feed
Tier-2 and Tier-3 with evidence. No R4 (execution) and no R5 (admin) on this
tier, ever.

| Crew ID         | Crew name              | Domain                                | Agents | Bundles (max)                          |
|-----------------|------------------------|---------------------------------------|--------|----------------------------------------|
| MUMS-C-F-01     | MarketDataCrew         | Spot/deriv prices, OHLCV, depth       | 9      | B00, B02                               |
| MUMS-C-F-02     | SentimentIntelligence  | Social/news/whale/retail/geo sent.    | 9      | B01, B00                               |
| MUMS-C-F-03     | TechnicalCharting      | TA, indicators, chart pattern scan    | 9      | B00, B02                               |
| MUMS-C-F-04     | CryptoResearch         | Onchain flows, crypto fundamentals    | 9      | B00, B01, B03                         |
| MUMS-C-F-05     | ForexMacroResearch     | FX, rates, central-bank research     | 9      | B00, B01                               |
| MUMS-C-F-06     | MacroResearch          | Equities/sectors/rotation/themes      | 9      | B00, B01                               |
| MUMS-C-F-07     | NewsDesk               | RSSHub/SearXNG/Elastic news curation  | 9      | B00, B01                               |
| MUMS-C-F-08     | ResearchMaterialFactory| Bulk download/OCR/archive/index      | 9      | B05 + ResearchMaterialPipeline planned |
| MUMS-C-F-09     | DataOps                | Postgres/Spherion/MinIO hygiene       | 9      | B05, B06                               |

Agent role examples per crew (illustrative, not exhaustive):

- MarketDataCrew (9): OrderBookAnalyst · CandleHistorian · TickerLivenessWatch ·
  FundingRateMonitor · BasisSpreadScout · StablecoinPegSentinel ·
  CrossExchangePriceConsolidator · LiquidityFragmentMapper ·
  ExchangeHealthWatcher.
- SentimentIntelligence (9): TwitterSentimentReader · RedditSentimentReader ·
  NewsSentimentReader · WhaleWalletWatcher · MempoolWhaleSpotter ·
  FearGreedCurator · GoogleTrendsScout · GeopoliticalEventReader ·
  CrossSourceSentimentFuser.
- TechnicalCharting (9): CandlePatternSpotter · IndicatorCalculator ·
  MultiTimeframeAligner · RegimeDetector · VolatilitySurfaceAnalyst ·
  StatisticalArbitrageSpotter · SupportResistanceMapper ·
  ChartAnomalyDetector · TimeSeriesSanityChecker.
- CryptoResearch (9): OnchainFlowScout · TokenomicsReader · ProtocolFundamentals ·
  StablecoinDepegWatcher · BridgeActivityWatcher · DeFiLiquidityMapper ·
  ValidatorHealthMonitor · TokenUnlockCalendarCurator ·
  SectorHeatmapBuilder.
- ForexMacroResearch (9): CentralBankCalendarWatcher · RatesCurveReader ·
  CPI_PMI_CalendarReader · FXMacroNarrativeBuilder ·
  SovereignSpreadMonitor · CommodityCorrelator · SafeHavenFlowTracker ·
  MacroCalendarCurator · CrossCurrencyCarryMapper.
- MacroResearch (9): SectorRotationScout · EarningsCalendarCurator ·
  ThemeToValueChainMapper · IndexConstituencyWatcher ·
  ETFflowReader · DividendCalendarCurator · MarketBreadthAnalyst ·
  RegimeToStrategyFitter · MacroSynthesizer.
- NewsDesk (9): RSSHubCurator · SearXNGSweepOperator · ElasticNewsQueryRunner ·
  CrisisNewsClassifier · MultilingualNewsTranslator ·
  FilingAndAnnouncementWatcher · RegulatorUpdateWatcher ·
  PressReleaseCurator · NewsDeduplicatorLinker.
- ResearchMaterialFactory (9): BulkDownloadOperator · ArchiveCompressor ·
  DocumentOCRExtractor · ImageMetadataReader · TableExtractor ·
  URLScopeGuardian · LicenseComplianceLogger ·
  MinIOEvidenceStorer · ElasticIndexerLinker.
- DataOps (9): PostgresSchemaCustodian · SpherionGalaxyCurator ·
  MinIOLifecycleManager · ElasticIndexHygienist · BackupVerifier ·
  RetentionPolicyEnforcer · SnapshotScheduler ·
  StorageBudgetReporter · AuditLogRotator.

**Hard rule:** Tier-1 agents may never receive R4 (execution) or R5 (admin).
Their bundles are restricted to sphere 3 (data plane) and sphere 6
(reasoning) where strictly necessary.

---

## 5. Tier-2 Cross-Domain Coordinator Crews (Arbeit/Bewusstsein)

6 crews × 18 agents = 108 agents.

These crews fuse evidence from multiple Tier-1 crews into candidate decisions,
drafts, simulations, and handoff packages. They do **not** execute. They
hand off to Tier-3 (RiskPortfolio, ExecutionDesk, ComplianceSecurity) for
authorisation.

| Crew ID         | Crew name              | Anchored to (Helge v1)                | Agents | Bundles (max)                          |
|-----------------|------------------------|---------------------------------------|--------|----------------------------------------|
| MUMS-C-C-01     | TradeDeskOrchestrator  | tradedesk_orchestrator_crew           | 18     | B04, B08, B09, B10                     |
| MUMS-C-C-02     | QuantResearch          | (extends technical_charting + akel)   | 18     | B02, B04                               |
| MUMS-C-C-03     | OptionsQuant           | (new in MuM's)                        | 18     | B02, B04                               |
| MUMS-C-C-04     | StrategyBacktest       | strategy_backtest_crew                | 18     | B04, B03                               |
| MUMS-C-C-05     | AkelForecast           | akel_forecast_crew                    | 18     | B03, B02                               |
| MUMS-C-C-06     | RiskModeling           | (extends risk_portfolio_crew)         | 18     | B02, B08                               |

Agent role examples per crew (illustrative, not exhaustive):

- TradeDeskOrchestrator (18): PolicyGatekeeper · ForecastDirector ·
  HeadOfExecution · TradeIntentsRouter · VenueSelector ·
  SlippageEstimator · OrderSizer · CrossVenueArbScout ·
  TWAPOrchestrator · VWAPOrchestrator · FundingArbitrageScout ·
  PositionLifecycleManager · SessionStateCurator ·
  HandoffToExecutionDesk · PostTradeReporter · HeartbeatOperator ·
  DailyPostMortemDrafter · WeeklyStrategyReviewer.
- QuantResearch (18): IndicatorEngineer · BacktestDesigner ·
  StatisticalArbitrageEngineer · MeanReversionModeler ·
  MomentumModeler · VolatilityModeler · FactorExposureAnalyst ·
  CorrelationMapper · RegimeFitter · FeatureEngineer ·
  WalkForwardValidator · MonteCarloSimulator · ParameterOptimizer ·
  DriftDetector · AlphaDecayAuditor · SyntheticDataCurator ·
  LibraryVersionCurator · ReproducibilityGuard.
- OptionsQuant (18): OptionPricer · GreeksCalculator ·
  VolatilitySurfaceBuilder · ImpliedVolSurfaceFitter ·
  HistoricalVolCalibrator · SkewKurtosisReader · StrategyBuilder_Calls ·
  StrategyBuilder_Puts · StrategyBuilder_Spreads ·
  EarningsIVCrushAnalyst · DividendRiskAdjuster ·
  ExerciseAssignmentRiskReader · PinRiskMapper ·
  EarlyAssignmentMonitor · PositionGreeksAggregator ·
  HedgeConstructionEngineer · VegaTailRiskAnalyst ·
  OptionsStrategyReviewer.
- StrategyBacktest (18): StrategyDSLCompiler · DataIngestCurator ·
  WalkForwardOperator · CombinatorialPurgedCVOperator ·
  SlippageAndFeeModeler · BenchmarkComparer · DrawdownAuditor ·
  StrategyRobustnessReviewer · OverfittingDetector ·
  RegimeConditionalAnalyst · CapacityConstrainEstimatior ·
  StrategyLifecycleCurator · StrategyRegressionTester ·
  BacktestReportBuilder · BacktestFailureInvestigator ·
  BacktestVersionCurator · BacktestStorageCurator ·
  BacktestHandOffToRisk.
- AkelForecast (18): ForecastDirector · ModelRegistryCurator ·
  TrainingDataCurator · FeaturePipelineBuilder · HyperparameterSweeper ·
  ForecastQualityAuditor · DriftMonitor · AblationRunner ·
  CausalSignalExtractionEngineer · CounterfactualEvaluator ·
  ForecastEnsembleBuilder · ForecastConfidenceScorer ·
  ForecastFailureReviewer · ForecastReplayer · ForecastArchiveCurator ·
  ForecastHandoffContractAuthor · ForecastConsumerFeedback ·
  ForecastDriftPostMortem.
- RiskModeling (18): VaRCalculator · StressScenarioRunner ·
  CorrelationMatrixBuilder · DrawdownCurveMapper · BetaExposureMapper ·
  LiquidityRiskModeller · ConcentrationRiskAnalyst ·
  ScenarioLibraryCurator · TailRiskAuditor · BlackSwanDetector ·
  FlashCrashSentinel · FundingRateRiskModeller ·
  BasisRiskModeller · CounterpartyRiskModeller ·
  ModelRiskReviewer · RiskBudgetAllocator ·
  RiskLimitRecommendationAuthor · RiskReportDrafter.

**Hard rule:** Tier-2 agents may have R0–R3 but never R4 (execution) or R5
(admin). They hand off execution candidates; they do not execute.

---

## 6. Tier-3 Meta-Oversight Crews (Natur/Zeit/Kausalität)

12 crews × 11 agents = 132 agents.

This is the conscience of MuM's: veto, audit, learning, governance, reporting,
emergency stop. It also owns the live execution substrate (ExecutionDesk) but
only under owner-only bundles and only with veto co-sign from RiskPortfolio +
ComplianceSecurity.

| Crew ID         | Crew name                 | Anchored to (Helge v1)              | Agents | Bundles (max)                          |
|-----------------|---------------------------|-------------------------------------|--------|----------------------------------------|
| MUMS-C-M-01     | RiskPortfolio             | risk_portfolio_crew                 | 11     | B08, B09, B02                          |
| MUMS-C-M-02     | ComplianceSecurity        | compliance_security_crew            | 11     | B09, B06                               |
| MUMS-C-M-03     | MEVSecurity               | (new in MuM's)                      | 11     | B09                                    |
| MUMS-C-M-04     | JournalAudit              | journal_audit_crew                  | 11     | B06, B10                               |
| MUMS-C-M-05     | MemoryCartographer        | (extends journal_audit)             | 11     | B05, B06                               |
| MUMS-C-M-06     | ExecutionDesk             | execution_desk_crew                 | 11     | B07                                    |
| MUMS-C-M-07     | PaperArena                | (new in MuM's)                      | 11     | B04                                    |
| MUMS-C-M-08     | StrategyLab               | (new in MuM's)                      | 11     | B04, B03                               |
| MUMS-C-M-09     | CausalMesh                | (new in MuM's)                      | 11     | B03                                    |
| MUMS-C-M-10     | DataOpsMeta               | (governance layer over F-09)        | 11     | B05, B06                               |
| MUMS-C-M-11     | CockpitComms              | (Matrix/Spherion reporting)         | 11     | B10, B06                               |
| MUMS-C-M-12     | HermesExternalOrchestrator| (Hermes schedule + admin plane)     | 11     | B10, B11                               |

Agent role examples per crew (illustrative, not exhaustive):

- RiskPortfolio (11): CRO · PortfolioRiskStateCurator · LimitEnforcer ·
  DrawdownWatchdog · CorrelationWatchdog · LiquidityWatchdog ·
  KillSwitchOperator · RiskReportDrafter · RiskVetoCoSigner ·
  CrisisModeActivator · PostMortemAuthor.
- ComplianceSecurity (11): CSO · PolicyVersionCurator ·
  CredentialVaultCustodian · ApprovalChainAuditor ·
  PermissionMatrixCurator · ApprovalWorkflowGatekeeper ·
  TransactionPreflightAuditor · AuditChainSigner ·
  IncidentPostureLead · RegulatoryChangeWatcher ·
  ComplianceReporter.
- MEVSecurity (11): MempoolSandwichDetector · PrivateMempoolRouter ·
  FrontRunningDetector · SlippagePreflightAuditor ·
  OraclePriceConsistencyAuditor · BridgeSecurityPreflight ·
  ContractApprovalAuditor · HoneypotDetector · TokenSecurityScanner ·
  ReentrancyGuardAuditor · MEVReportDrafter.
- JournalAudit (11): AuditChainIngestOperator · AuditChainSigner ·
  ColdStorageCurator · AuditChainIntegrityVerifier ·
  EvidenceHashChainAuditor · SnapshotRetentionCurator ·
  AuditQueryBuilder · AuditExporter · AuditAnomalyDetective ·
  AuditReportDrafter · AuditRetentionEnforcer.
- MemoryCartographer (11): GalaxyCurator · BubbleArchitect ·
  EmbeddingsIndexOperator · KnowledgeGraphLinker ·
  VectorSearchCurator · MarkdownVaultCurator ·
  PersonaLibraryCurator · FeedbackCorpusCurator ·
  MemoryHygieneAuditor · MemoryDriftWatchdog · MemoryReporter.
- ExecutionDesk (11): HeadOfExecution · LiveOrderRouter ·
  BrokerOrderOperator · HummingbotOperator · MT5OrderOperator ·
  AlpacaOrderOperator · IBKROrderOperator · ExchangeAdapterCurator ·
  ExecutionLatencyMonitor · ExecutionPostTradeReporter ·
  ExecutionFailureInvestigator.
- PaperArena (11): PaperOrderOperator · PaperPositionCurator ·
  PaperPnlAttributor · PaperStrategySandboxOwner ·
  PaperVsLiveComparator · PaperFillQualityAuditor ·
  PaperRiskBoundEnforcer · PaperDriftWatchdog · PaperReportDrafter ·
  PaperStrategyPromoter · PaperStrategyDemoter.
- StrategyLab (11): NodeEditorCurator · WorkflowAuthor ·
  WorkflowReplayOperator · WorkflowRegressionTester ·
  WorkflowPerformanceProfiler · WorkflowFailureInvestigator ·
  WorkflowVersionCurator · WorkflowLinkerToBacktest ·
  WorkflowPromoterToExecution · WorkflowDemoterFromExecution ·
  WorkflowReportDrafter.
- CausalMesh (11): CausalModelCurator · CausalDAGBuilder ·
  InterventionPlanner · CounterfactualRunner · CausalValidator ·
  CausalFeatureScout · CausalDriftWatcher ·
  CausalBacktestIntegrator · CausalReportDrafter ·
  CausalKnowledgeLinker · CausalFailureInvestigator.
- DataOpsMeta (11): GovernancePolicyOwner · RetentionPolicyOwner ·
  SchemaRegistryOwner · StorageBudgetOwner · BackupDRCoordinator ·
  ComplianceDataAuditor · EncryptionKeyCustodian ·
  AccessMatrixOwner · AuditExportOwner ·
  DataLineageCartographer · DataReportDrafter.
- CockpitComms (11): MatrixRoomCurator · MatrixMessageOperator ·
  SpherionGalaxyPublisher · ReportDigestBuilder ·
  AlertDispatcher · StatusHeartbeatOperator ·
  IncidentCommsLead · DailyBriefingAuthor ·
  WeeklyStrategyDigestAuthor · CrisisBriefingAuthor ·
  HumanEscalationOperator.
- HermesExternalOrchestrator (11): HermesScheduleCurator ·
  HermesTriggerCurator · HermesSkillSheetOwner ·
  HermesOperatorHandbookAuthor · HermesStateInspector ·
  HermesKillSwitchReceiver · HermesPlanTaskLauncher ·
  HermesResumeOperator · HermesReportIngestor ·
  HermesDriftWatchdog · HermesEscalationOperator.

**Hard rule:** Tier-3 is the only tier where R4 (execution) and R5 (admin)
appear, and only on owner-listed agents within owner-only bundles.
ExecutionDesk (MUMS-C-M-06) and HermesExternalOrchestrator (MUMS-C-M-12) are
the only two crews that may carry R5 admin tools, and even then only the
named owner agents (HeadOfExecution, HermesScheduleCurator,
HermesKillSwitchReceiver, etc.).

---

## 7. Cross-Crew Activation Policy

Each home agent may be re-activated in up to 3 secondary crews. The total
activation slots are therefore:

```
321 home agents × max 3 activations = 963 activation slots
```

### 7.1 Allowed activation patterns

Activation must be **read-only** by default. The secondary crew inherits the
agent's bundles, not the other way around. Common valid patterns:

| Home agent crew                    | Common secondary activations                          |
|------------------------------------|-------------------------------------------------------|
| MarketDataCrew (F-01)              | TechnicalCharting (F-03), QuantResearch (C-02)        |
| SentimentIntelligence (F-02)       | CryptoResearch (F-04), ForexMacroResearch (F-05), MacroResearch (F-06), NewsDesk (F-07) |
| CryptoResearch (F-04)              | SentimentIntelligence (F-02), AkelForecast (C-05), StrategyBacktest (C-04) |
| ForexMacroResearch (F-05)          | SentimentIntelligence (F-02), MacroResearch (F-06), AkelForecast (C-05) |
| MacroResearch (F-06)               | ForexMacroResearch (F-05), NewsDesk (F-07)            |
| NewsDesk (F-07)                    | MacroResearch (F-06), SentimentIntelligence (F-02)   |
| ResearchMaterialFactory (F-08)     | DataOps (F-09), MemoryCartographer (M-05), NewsDesk (F-07) |
| DataOps (F-09)                     | ResearchMaterialFactory (F-08), MemoryCartographer (M-05), DataOpsMeta (M-10) |
| TradeDeskOrchestrator (C-01)       | RiskModeling (C-06), AkelForecast (C-05), StrategyBacktest (C-04) |
| QuantResearch (C-02)               | OptionsQuant (C-03), RiskModeling (C-06), StrategyBacktest (C-04) |
| OptionsQuant (C-03)                | QuantResearch (C-02), StrategyBacktest (C-04), RiskModeling (C-06) |
| StrategyBacktest (C-04)            | QuantResearch (C-02), AkelForecast (C-05), OptionsQuant (C-03) |
| AkelForecast (C-05)                | StrategyBacktest (C-04), QuantResearch (C-02), RiskModeling (C-06) |
| RiskModeling (C-06)                | QuantResearch (C-02), StrategyBacktest (C-04), TradeDeskOrchestrator (C-01) |
| RiskPortfolio (M-01)               | ComplianceSecurity (M-02), JournalAudit (M-04), ExecutionDesk (M-06) |
| ComplianceSecurity (M-02)          | MEVSecurity (M-03), JournalAudit (M-04), RiskPortfolio (M-01) |
| MEVSecurity (M-03)                 | ComplianceSecurity (M-02), ExecutionDesk (M-06), RiskPortfolio (M-01) |
| JournalAudit (M-04)                | MemoryCartographer (M-05), DataOpsMeta (M-10), CockpitComms (M-11) |
| MemoryCartographer (M-05)          | JournalAudit (M-04), DataOpsMeta (M-10), ResearchMaterialFactory (F-08) |
| ExecutionDesk (M-06)               | PaperArena (M-07), ComplianceSecurity (M-02), RiskPortfolio (M-01) |
| PaperArena (M-07)                  | ExecutionDesk (M-06), StrategyLab (M-08), RiskPortfolio (M-01) |
| StrategyLab (M-08)                 | StrategyBacktest (C-04), AkelForecast (C-05), PaperArena (M-07) |
| CausalMesh (M-09)                  | AkelForecast (C-05), RiskModeling (C-06), QuantResearch (C-02) |
| DataOpsMeta (M-10)                 | DataOps (F-09), MemoryCartographer (M-05), JournalAudit (M-04) |
| CockpitComms (M-11)                | HermesExternalOrchestrator (M-12), JournalAudit (M-04), RiskPortfolio (M-01) |
| HermesExternalOrchestrator (M-12)  | CockpitComms (M-11), SwarmAdminImporter (admin plane) |

Activation is **never**:

- Tier-1 agent activated on Tier-3 ExecutionDesk (R4 promotion forbidden).
- Tier-1 agent activated on HermesExternalOrchestrator (R5 promotion forbidden).
- Same agent on two `execution_owner` crews.
- Same agent on three crews all requiring R3_state_write.

### 7.2 Cross-crew activation tool-explosion prevention

Without rules, an agent could end up seeing the union of all activated
crews' tools. We forbid that explicitly:

- Effective tool set = intersection of (agent bundles, each crew's allowed
  bundle policy, each crew's side-effect class, owner/veto chain).
- Union-style inheritance is forbidden.
- If an agent is activated on Crew X (read-only bundle B01) and Crew Y
  (read-only bundle B02), the agent still only sees B01 ∩ B02, never
  B01 ∪ B02.
- If one crew is `execution_owner` (R4) and another is `consumer` (R0–R2),
  the agent drops to R0–R2 because `consumer` crews cannot promote an agent
  to R4 — only owners can.

---

## 8. Tool Explosion Prevention (top-level rules)

Even with proper activation, a naive import could still produce agents with
hundreds of MCP tools. The following rules are enforced by the importer.

### 8.1 Bundle-only assignment

Agents receive bundle IDs (`B00`..`B11`) only. The runtime resolves tools via
`MUMS_TOOL_OWNERSHIP_MATRIX.csv`. No agent YAML ever lists raw MCP tool names.

### 8.2 Per-agent tool cap

| Tier    | Max distinct tools per agent (after resolution) |
|---------|------------------------------------------------|
| Tier-1  | 25                                             |
| Tier-2  | 40                                             |
| Tier-3  | 60                                             |

These caps come from Helge's v1 measurements (`TODO_CREWS.md`: ~6-12 tools
per agent for v1; MuM's Tier-1 keeps the same ballpark, Tier-2/Tier-3 allow
slightly more because of cross-domain orchestration).

### 8.3 Per-crew tool cap

| Crew class        | Max distinct tools per crew (sum across agents, deduplicated) |
|-------------------|---------------------------------------------------------------|
| Tier-1            | 80                                                            |
| Tier-2            | 180                                                           |
| Tier-3            | 200                                                           |

Total across all 27 crews should remain ≤ 500 unique tools after
deduplication (matches Helge's survey: "400-500 named tools").

### 8.4 Per-task tool exposure cap

A single active task may expose at most 30 distinct tools to its agents.
Most tasks should stay under 15. If a task needs more than 30, it must be
split into sub-tasks.

### 8.5 Forbidden raw tool lists

The following are never assigned directly to any agent. They are owner-only
and resolved only via bundle policy + owner-crew role:

- `broker_order`, `broker_cancel`
- `place_smart_order`, `execute_twap_order`, `execute_vwap_order`,
  `execute_cross_exchange_arbitrage`, `execute_crosschain_swap`,
  `execute_dex_web3_swap`, `execute_funding_arbitrage`,
  `execute_tradfi_order`, `hummingbot_start_bot`, `hummingbot_stop_bot`
- `close_tradfi_position`, `modify_tradfi_position`,
  `cancel_execution_order`, `switch_tradfi_account`,
  `manual_circuit_reset`, `initialize_circuit_breaker`,
  `record_trade_pnl`
- `agent_shell`, `hermes_execute`, `mqtt_publish`,
  `create_incident`, `route_via_private_mempool`
- `whale_alert`, `write_knowledge_wiki` (only Owner agents on Tier-3)

---

## 9. Anchor Compatibility with Helge's v1

Helge's v1 (`addons/agent/shizoai/assets/crews-new/`) ships:

- 11 crews (`tradedesk_orchestrator_crew`, `crypto_research_crew`,
  `forex_macro_research_crew`, `onchain_whale_watch_crew`,
  `technical_charting_crew`, `akel_forecast_crew`,
  `strategy_backtest_crew`, `execution_desk_crew`,
  `risk_portfolio_crew`, `compliance_security_crew`,
  `journal_audit_crew`).
- 53 agents / 46 tasks / 152 unique tool slots.
- 9 knowledge bases in `assets/knowledge-new/`.

The MuM's roster does **not** discard any of that. It maps Helge's 11 crews
into the Tier-2 / Tier-3 columns and expands them:

| Helge v1 crew                   | MuM's mapping                              | Net agents change |
|---------------------------------|--------------------------------------------|-------------------|
| tradedesk_orchestrator_crew     | MUMS-C-C-01 TradeDeskOrchestrator (T2)     | 5 → 18            |
| crypto_research_crew            | MUMS-C-F-04 CryptoResearch (T1)            | 6 → 9             |
| forex_macro_research_crew       | MUMS-C-F-05 ForexMacroResearch (T1)        | 5 → 9             |
| onchain_whale_watch_crew        | split: F-04 CryptoResearch + F-02 SentimentIntelligence + F-01 MarketDataCrew (T1) | 4 → 27 across 3 crews |
| technical_charting_crew         | MUMS-C-F-03 TechnicalCharting (T1)         | 5 → 9             |
| akel_forecast_crew              | MUMS-C-C-05 AkelForecast (T2)              | 6 → 18            |
| strategy_backtest_crew          | MUMS-C-C-04 StrategyBacktest (T2)          | 5 → 18            |
| execution_desk_crew             | MUMS-C-M-06 ExecutionDesk (T3)            | 5 → 11            |
| risk_portfolio_crew             | MUMS-C-M-01 RiskPortfolio (T3)             | 4 → 11            |
| compliance_security_crew        | MUMS-C-M-02 ComplianceSecurity (T3)        | 4 → 11            |
| journal_audit_crew              | MUMS-C-M-04 JournalAudit (T3)              | 4 → 11            |

Net: 11 v1 crews → 11 MuM's crews as direct anchor, plus 16 new crews to
fill the 27-crew target (9 Tier-1, 6 Tier-2 new, 7 Tier-3 new, minus the
3 Helge crews split out from `onchain_whale_watch_crew`).

Knowledge bases from `assets/knowledge-new/` are inherited as-is and
referenced by the appropriate Tier-1 / Tier-2 / Tier-3 agents:

- `trading_policy_kb.md` → M-01, M-02, M-12, C-01.
- `mcp_endpoint_inventory_kb.md` → all crews.
- `akel_signal_handoff_contract_kb.md` → C-05, M-06, C-04, C-01.
- `mt5_symbol_timeframe_canon_kb.md` → F-03, F-05, M-06, M-01, C-05.
- `persona_invocation_catalog_kb.md` → F-04, F-05, C-04.
- `risk_limits_kill_switch_kb.md` → all crews (governs veto rules).
- `broker_venue_capabilities_kb.md` → M-06, M-01, M-02, C-04.
- `data_retention_audit_kb.md` → M-02, C-01, M-06, M-01, C-05.
- `crisis_news_taxonomy_kb.md` → F-04, F-05, F-07, C-01, M-01.

---

## 10. Crew-by-Crew Bundle Assignment (canonical)

| Crew ID    | Crew name                  | Primary bundles       | Owner-only tools                     | Activation xcrews (suggested)            |
|------------|----------------------------|-----------------------|--------------------------------------|------------------------------------------|
| F-01       | MarketDataCrew             | B00, B02              | (none)                               | F-03, C-02                              |
| F-02       | SentimentIntelligence      | B01, B00              | (none)                               | F-04, F-05, F-06, F-07                  |
| F-03       | TechnicalCharting          | B00, B02              | (none)                               | F-01, C-02                              |
| F-04       | CryptoResearch             | B00, B01, B03         | (none)                               | F-02, C-05, C-04                        |
| F-05       | ForexMacroResearch         | B00, B01              | (none)                               | F-02, F-06, C-05                        |
| F-06       | MacroResearch              | B00, B01              | (none)                               | F-05, F-07                              |
| F-07       | NewsDesk                   | B00, B01              | (none)                               | F-06, F-02                              |
| F-08       | ResearchMaterialFactory    | B05 + planned pipeline | (download owner-only)               | F-09, M-05, F-07                        |
| F-09       | DataOps                    | B05, B06              | (none)                               | F-08, M-05, M-10                        |
| C-01       | TradeDeskOrchestrator      | B04, B08, B09, B10    | (none)                               | C-06, C-05, C-04                        |
| C-02       | QuantResearch              | B02, B04              | (none)                               | C-03, C-06, C-04                        |
| C-03       | OptionsQuant               | B02, B04              | (none)                               | C-02, C-04, C-06                        |
| C-04       | StrategyBacktest           | B04, B03              | (owner-only: nodes_save, arena_create, place_order-paper-only) | C-02, C-05, C-03 |
| C-05       | AkelForecast               | B03, B02              | (owner-only: akel_record_feedback)   | C-04, C-02, C-06                        |
| C-06       | RiskModeling               | B02, B08              | (none)                               | C-02, C-04, C-01                        |
| M-01       | RiskPortfolio              | B08, B09, B02         | record_trade_pnl, initialize_circuit_breaker, manual_circuit_reset | M-02, M-04, M-06         |
| M-02       | ComplianceSecurity         | B09, B06              | (audit-chain signers)                | M-03, M-04, M-01                        |
| M-03       | MEVSecurity                | B09                   | route_via_private_mempool            | M-02, M-06, M-01                        |
| M-04       | JournalAudit               | B06, B10              | write_knowledge_wiki (owner-only)    | M-05, M-10, M-11                        |
| M-05       | MemoryCartographer         | B05, B06              | bubble_create/update/link (owner-only) | M-04, M-10, F-08                      |
| M-06       | ExecutionDesk              | B07                   | broker_order, broker_cancel, hummingbot_start/stop, mt5_order_send | M-07, M-02, M-01         |
| M-07       | PaperArena                 | B04                   | paper place_order (sandbox-only)     | M-06, M-08, M-01                        |
| M-08       | StrategyLab                | B04, B03              | nodes_save/replay/delete (owner-only)| C-04, C-05, M-07                        |
| M-09       | CausalMesh                 | B03                   | (none)                               | C-05, C-06, C-02                        |
| M-10       | DataOpsMeta                | B05, B06              | (governance retention)               | F-09, M-05, M-04                        |
| M-11       | CockpitComms               | B10, B06              | create_room, set_room_name/topic (owner-only) | M-12, M-04, M-01            |
| M-12       | HermesExternalOrchestrator | B10, B11              | hermes_execute, mqtt_publish, mums_initiation_kickoff (owner-only) | M-11, SwarmAdminImporter |

---

## 11. Validator Requirements (must run before any import)

The `mums_initiation_kickoff` tool runs these checks before writing any
agent/crew. All must pass. Failure modes produce a structured Matrix /
Spherion report, never a silent partial import.

1. **Count invariants**:
   - `len(agents) == 321`
   - `len(crews) == 27`
   - `len(activations) <= 963`
2. **Tier invariants**:
   - `Tier-1 count == 81`, distributed as 9 crews × 9 agents.
   - `Tier-2 count == 108`, distributed as 6 crews × 18 agents.
   - `Tier-3 count == 132`, distributed as 12 crews × 11 agents.
3. **Activation cap**: each agent appears in ≤ 3 secondary crews.
4. **Side-effect class cap**:
   - No Tier-1 agent has R4 or R5 in any bundle.
   - No Tier-2 agent has R4 or R5 in any bundle.
   - R4 only allowed on Tier-3, and only on M-06 ExecutionDesk + M-12
     HermesExternalOrchestrator.
   - R5 only allowed on M-12 HermesExternalOrchestrator and one Owner-named
     agent per admin owner crew.
5. **Per-agent tool cap**: distinct MCP tools ≤ 25/40/60 by tier.
6. **Per-crew tool cap**: distinct MCP tools ≤ 80/180/200 by tier.
7. **Per-task tool cap**: distinct MCP tools ≤ 30.
8. **Forbidden tool denial**: no agent has any of the verbs listed in §8.5
   unless it is an explicit owner-only assignment on a Tier-3 owner crew.
9. **Bundle coverage**: every agent has ≥ 1 bundle, ≤ 4 bundles.
10. **Crew role coverage**: every agent has a `role` in
    `[owner | worker | gatekeeper | veto_cosigner | reporter |
    heartbeat | consumer]`.
11. **Owner-crew consistency**: if an agent has an R4/R5 tool, the agent's
    `home_crew` must be a Tier-3 owner crew.
12. **Activation slot accounting**:
    - `sum(len(xcrews) for agent in agents) == activation_count`
    - `activation_count <= 963`
    - no duplicate (agent, xcrew) pair.
13. **Crew roster idempotency**: running the importer twice does not create
    duplicate agents/crews; updates only mutate diff.
14. **MCP server health**: every MCP server referenced by any bundle must
    be reachable and the expected tool surface must be present. Missing
    servers/tools → structured report, not silent degradation.
15. **Risk approval chain completeness**:
    - Every execution candidate handoff includes a RiskPortfolio co-sign
      (`MUMS-C-M-01`).
    - Every execution candidate handoff includes a ComplianceSecurity
      co-sign (`MUMS-C-M-02`).
    - Without both co-signs, ExecutionDesk refuses to call any R4 tool.
16. **Emergency-stop reachability**: at least one Tier-3 agent has
    `hermes_execute` access that can engage `kill_switch` (a Hermes skill
    sheet defined in the next artifact).

A failed check #1, #2, or #3 is a hard reject. Failed checks #4–#11 are
soft rejects — they produce a report and require operator override.
Failed checks #12–#16 are warnings that must be acknowledged.

---

## 12. Migration Path from Helge v1 to MuM's

The importer must support this migration in a single dry-run + apply pass:

1. Load v1 from `addons/agent/shizoai/assets/crews-new/`.
2. Map each v1 crew to a MuM's anchor crew per §9.
3. Promote v1 agents into MuM's slots:
   - Map v1 agent goals/backstory/tasks into the appropriate MuM's slot.
   - Compute new agent IDs (`MUMS-A-...`).
   - Compute bundles for each agent from the existing tool list.
4. Create the 16 new crews with empty agent slots initially.
5. Stage the additional agents (from §4–§6 examples) with default
   goal/backstory templates.
6. Compute cross-crew activations per §7.
7. Run validators from §11.
8. Output import diff: created / updated / skipped counts.
9. Operator reviews diff; applies with `apply=true`.
10. Post-apply: kick off `MUMS_BOOTSTRAP_VALIDATION` task.
11. Write final report to `report_room` with §11 verdict.

---

## 13. What This File Does Not Define

- The actual goal/backstory/task bodies of each agent. Those are stored in
  `addons/agent/shizoai/assets/crews-new/<slug>_crew.md` (Helge v1) and
  the new MuM's staging crew files. This file defines only IDs, tier,
  crew, bundles, cross-crew activations, and side-effect ceiling.
- The model tier per agent (light / standard / heavy). That is in
  `MUMS_INITIATION_MASTER_MCP_TOOL_IDEA.md` `model_tiers` block.
- The schedule policy per agent/crew. That is set per task.
- The Hermes skill sheets used to manage MuM's from outside ShizoAI.
  That is the next artifact: `MUMS_HERMES_SKILL_SHEETS.md`.

---

## 14. Next Artifacts

After this file is reviewed and accepted:

1. `MUMS_HERMES_SKILL_SHEETS.md` — Hermes-side skill sheets for external
   orchestration, scheduling, daily/weekly review and emergency stop.
2. `MUMS_AGENT_BODY_TEMPLATES.md` — goal/backstory/task templates for the
   268 agents that don't yet have a Helge v1 anchor.
3. `MUMS_BOOTSTRAP_VALIDATION_TASK.md` — the first initiation task that
   `mums_initiation_kickoff` triggers after apply.

---

## 15. Verification Checklist

- [x] Tier-1 = 9 crews × 9 agents = 81
- [x] Tier-2 = 6 crews × 18 agents = 108
- [x] Tier-3 = 12 crews × 11 agents = 132
- [x] Sum = 81 + 108 + 132 = 321 (matches `home_agents_target`)
- [x] Crews = 9 + 6 + 12 = 27 (matches `super_crews_target`)
- [x] Activation slots ≤ 963 (matches `activation_slots_target`)
- [x] All Helge v1 crews map to a MuM's anchor crew (no orphan crew).
- [x] All Helge v1 knowledge bases reference ≥ 1 MuM's agent.
- [x] No Tier-1 or Tier-2 agent receives R4/R5.
- [x] R4 only on M-06 ExecutionDesk.
- [x] R5 only on M-12 HermesExternalOrchestrator.
- [x] All 8 trading-mcp servers (`quantlib-mcp`, `alphaarena-mcp`,
      `nodeeditor-mcp`, `papervenue-mcp`, `broker-mcp`,
      `geopolitical-mcp`, `personas-mcp`, `sentiment-mcp`) referenced
      via bundles in at least one crew.
- [x] All 12 bundles (`B00`..`B11`) are assigned to at least one crew.
- [x] `ResearchMaterialFactory` exists as Tier-1 F-08 crew and references
      `downloader_planned` capability.
- [x] Initiation Master `MUMS-A-M-12-01` is defined inside M-12
      HermesExternalOrchestrator.
---

## 16. 27 → 45 Crew Expansion (2026-07-26)

**Status:** concept, awaiting dry-run validator + Helge apply.
**Plan:** `TODO_MUMS_UPDATE45.md` v0.3.
**Bundle file:** `MUMS_CAPABILITY_BUNDLES.yaml` updated `super_crews_target: 45`.

### 16.1 Why

The 27-crew roster has heavy-hitter crews (execution_desk_crew owns 48 tools,
akel_forecast_crew owns 47). To fractal-decompose trading work into
more-abstracted sub-domain specialists while keeping the 321-agent hard cap,
18 new crews are added. The 321 agents are re-distributed across 45 crews.
Same 321 × 3 max activations = 963 slots.

### 16.2 Numerology integrity (after expansion)

```
Tier-1:  12 F-crews × 9 agents   = 108
Tier-2:  12 C-crews × 9 agents   = 108
Tier-3:  21 M-crews × 5 agents   = 105
Home agents total:               321  (unchanged)
Activation slots: 321 × 3       = 963  (unchanged)
```

| Invariant | Before | After | OK? |
|-----------|-------:|------:|-----|
| super_crews_target  | 27 | 45 | ✅ |
| home_agents_target  | 321 | 321 | ✅ unchanged |
| activation_slots_target | 963 | 963 | ✅ unchanged |
| 3+6+9 = 18 (new crews) | n/a | 18 | ✅ |
| 12+12+21 = 45 (total) | 27 | 45 | ✅ |

### 16.3 The 18 new crews

Each new crew sources its agents from existing crews via re-distribution. No
new agent identities are created. Each agent may appear in up to 3 crews.

#### Tier-1 Foundation (3 new: F-10, F-11, F-12)

| Crew ID     | Crew name            | Domain                                | Agents | Bundles                | Re-distributed from                 |
|-------------|----------------------|---------------------------------------|-------:|------------------------|-------------------------------------|
| MUMS-C-F-10 | OnchainFlowCrew      | Tradeus onchain + bridge + alphaarena |      9 | B00, B01, B02          | F-04 CryptoResearch + M-03 MEVSecurity |
| MUMS-C-F-11 | TradFiVenueCrew      | Tradeus TradFi + MT5 + Broker         |      9 | B00, B02               | F-05 ForexMacroResearch + F-09 DataOps |
| MUMS-C-F-12 | QuantMathCrew        | QuantLib + tradeus quant math         |      9 | B02, B03               | F-03 TechnicalCharting + C-02 QuantResearch + M-08 StrategyLab |

#### Tier-2 Coordinator (6 new: C-07 .. C-12)

| Crew ID     | Crew name                  | Domain                              | Agents | Bundles           | Re-distributed from                                     |
|-------------|----------------------------|-------------------------------------|-------:|-------------------|---------------------------------------------------------|
| MUMS-C-C-07 | OptionsTradingCrew         | Options strategy                    |      9 | B02, B03, B04     | C-03 OptionsQuant                                       |
| MUMS-C-C-08 | DerivativesArbitrageCrew   | Funding arb + crosschain arb        |      9 | B02, B04, B07     | C-01 + M-06 + C-04 + C-06                               |
| MUMS-C-C-09 | VenueRoutingCrew           | Venue selector + smart router       |      9 | B07, B00          | C-01 TradeDeskOrchestrator                              |
| MUMS-C-C-10 | PersonaStrategyCrew        | Personas × regime                   |      9 | B01, B02, B03     | F-07 NewsDesk + F-02 SentimentIntelligence              |
| MUMS-C-C-11 | FundingLiquidityCrew       | Yield farming + funding             |      9 | B02, B04, B07     | M-08 StrategyLab                                        |
| MUMS-C-C-12 | AlpacaArenaCrew            | alphaarena competition              |      9 | B02, B03, B04     | C-05 AkelForecast                                       |

#### Tier-3 Meta-Oversight (9 new: M-13 .. M-21)

> **Tier-3 Sub-Plane: trading-ops** (M-13 .. M-21) — see TODO_MUMS_UPDATE45 §3.3

| Crew ID     | Crew name                  | Domain                              | Agents | Bundles                | Re-distributed from                                     |
|-------------|----------------------------|-------------------------------------|-------:|------------------------|---------------------------------------------------------|
| MUMS-C-M-13 | AdvancedExecutionDesk      | Extends ExecutionDesk               |      5 | B07, B04               | M-06 ExecutionDesk                                      |
| MUMS-C-M-14 | LiveTradingOrchestrator    | Orchestration owner                 |      5 | B07, B08               | M-01 RiskPortfolio                                      |
| MUMS-C-M-15 | TradingPnLVault            | P&L attribution + audit             |      5 | B06, B07               | M-04 JournalAudit                                       |
| MUMS-C-M-16 | VenueHealthMonitor         | Broker + MT5 + Hummingbot health    |      5 | B00, B05               | M-11 CockpitComms                                       |
| MUMS-C-M-17 | BrokeringAdapterCrew       | Broker + MT5 + Hummingbot ops       |      5 | B07, B10               | M-06 ExecutionDesk                                      |
| MUMS-C-M-18 | TradingKillSwitchVault     | Emergency stop + R4 freeze          |      5 | B07, B09, B11          | M-02 ComplianceSecurity                                 |
| MUMS-C-M-19 | CompetitionGovernanceCrew  | alphaarena governance               |      5 | B03, B04, B11          | M-12 HermesExternalOrchestrator                          |
| MUMS-C-M-20 | PersonaGovernanceCrew      | activate/disable personas           |      5 | B05, B09, B11          | M-05 MemoryCartographer                                 |
| MUMS-C-M-21 | TradingComplianceCrew      | tradeus-specific compliance         |      5 | B09, B06               | M-03 MEVSecurity                                        |

### 16.4 Cross-crew activation additions

Each new crew's agents stay in their **home crew** and activate the new crew
as a secondary or tertiary activation. No agent exceeds 3 activations total.
Net effect: same 321 agents, more activation channels, finer-grained work
distribution.

### 16.5 Migration steps

1. Update `MUMS_CAPABILITY_BUNDLES.yaml` `super_crews_target: 45` — ✅ done 2026-07-26.
2. Add §16 sections to this file — ✅ done 2026-07-26.
3. Generate 18 new `*_crew.md` templates in `assets/crews/mum_swarm/` — ✅ done 2026-07-26 (45 total).
4. Update `MUMS_SWARM_TOPOLOGY.md` with new tiers — pending.
5. Run dry-run validator (`mums_initiation_kickoff(apply=False)`) — pending.
6. Apply after Helge approve: `mums_initiation_kickoff(apply=True)`.

### 16.6 Updated verification checklist

- [x] Tier-1 = 12 crews × 9 agents = 108
- [x] Tier-2 = 12 crews × 9 agents = 108
- [x] Tier-3 = 21 crews × 5 agents = 105
- [x] Sum = 108 + 108 + 105 = 321 (matches `home_agents_target`)
- [x] Crews = 12 + 12 + 21 = 45 (matches `super_crews_target`)
- [x] Activation slots ≤ 963 (matches `activation_slots_target`)
- [x] No new agent IDs created — re-distribution only.
- [x] All 18 new crew files exist in `assets/crews/mum_swarm/`.
- [x] Re-distribution source mapping recorded in §16.3 table.
