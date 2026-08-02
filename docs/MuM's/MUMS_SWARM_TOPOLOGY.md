# MuM's Swarm Topology
# Multiple-unified-Master'Swarm / Megalodon planning artifact
# 2026-07-26: updated to 45 crews / 321 agents / 963 slots (v0.2-megalodon-45).
# 18 new crews: F-10..F-12, C-07..C-12, M-13..M-21. Same 321 agents via re-distribution.

> Visual architecture of the 27-crew / 321-agent swarm.
> Renders as Mermaid in GitHub / GitLab / VS Code Markdown preview.

Source: `MUMS_AGENT_ROSTER_PLAN.md` + `MUMS_CAPABILITY_BUNDLES.yaml` + `MUMS_HERMES_SKILL_SHEETS.md`

---

## High-level tier overview (45 crews / 321 agents / 963 slots — 2026-07-26 v0.2)

```mermaid
graph TB
    subgraph "Tier-3 Meta-Oversight (21 crews × 5 agents = 105) — Sub-plane: trading-ops M-13..M-21"
        M01[RiskPortfolio]
        M02[ComplianceSecurity]
        M03[MEVSecurity]
        M04[JournalAudit]
        M05[MemoryCartographer]
        M06[ExecutionDesk]
        M07[PaperArena]
        M08[StrategyLab]
        M09[CausalMesh]
        M10[DataOpsMeta]
        M11[CockpitComms]
        M12[HermesExternalOrchestrator]
        M13[AdvancedExecutionDesk]
        M14[LiveTradingOrchestrator]
        M15[TradingPnLVault]
        M16[VenueHealthMonitor]
        M17[BrokeringAdapterCrew]
        M18[TradingKillSwitchVault]
        M19[CompetitionGovernanceCrew]
        M20[PersonaGovernanceCrew]
        M21[TradingComplianceCrew]
    end

    subgraph "Tier-2 Cross-Domain Coordination (12 crews × 9 agents = 108)"
        C01[TradeDeskOrchestrator]
        C02[QuantResearch]
        C03[OptionsQuant]
        C04[StrategyBacktest]
        C05[AkelForecast]
        C06[RiskModeling]
        C07[OptionsTradingCrew]
        C08[DerivativesArbitrageCrew]
        C09[VenueRoutingCrew]
        C10[PersonaStrategyCrew]
        C11[FundingLiquidityCrew]
        C12[AlpacaArenaCrew]
    end

    subgraph "Tier-1 Foundation Specialists (12 crews × 9 agents = 108)"
        F01[MarketDataCrew]
        F02[SentimentIntelligence]
        F03[TechnicalCharting]
        F04[CryptoResearch]
        F05[ForexMacroResearch]
        F06[MacroResearch]
        F07[NewsDesk]
        F08[ResearchMaterialFactory]
        F09[DataOps]
        F10[OnchainFlowCrew]
        F11[TradFiVenueCrew]
        F12[QuantMathCrew]
    end

    M12 -.->|operator interface| Operator[Operator/Hermes]
    Operator -.->|MUM-STOP / RESUME-RISKED| M12
    Operator -.->|daily digest| M11
    Operator -.->|kill switch| M18
    M01 -.->|risk veto| C01
    M02 -.->|compliance cosign| C01
    M14 -.->|live orchestration| M13
    M13 -.->|R4 execution| Brokers[Brokers / Hummingbot / MT5]
    M18 -.->|emergency freeze| M13
    F01 -.->|market data| C01
    F10 -.->|onchain flow| C08
    F11 -.->|TradFi venues| C09
    F12 -.->|quant math| C07
    C01 -.->|trade intents| M13
    C07 -.->|options strategy| M13
    C08 -.->|arbitrage handoff| M14
    C09 -.->|venue routing| M13
    C11 -.->|funding handoff| M14
    C12 -.->|competition| M19
    C04 -.->|promoted strategies| M07
    M07 -.->|paper trades| C04
    M19 -.->|alphaarena governance| M12
    M20 -.->|persona governance| M10
    M21 -.->|trading compliance| M02
```

---

## Operator surface (Hermes skill flow)

```mermaid
graph LR
    Operator[Operator<br/>helge@o0rb] -->|slash / chat| Hermes[Hermes Chat Client]

    Hermes -->|read-only| S1[mums-status]
    Hermes -->|read-only| S2[mums-trace]
    Hermes -->|read-only| S3[mums-execution-health]
    Hermes -->|read-only| S4[mums-data-quality]
    Hermes -->|read-only| S5[mums-market-condition]

    Hermes -->|rhythm| S6[mums-daily-digest<br/>08:30 weekdays]
    Hermes -->|rhythm| S7[mums-weekly-strategy<br/>Sat 10:00]
    Hermes -->|rhythm| S8[mums-monthly-postmortem<br/>1st Sun]

    Hermes -->|R3 state| S9[mums-xcrew-add]
    Hermes -->|R3 state| S10[mums-schedule]
    Hermes -->|R3 state| S11[mums-bootstrap-init]

    Hermes -->|R5 kill| S12[mums-emergency-stop<br/>MUM-STOP]
    Hermes -->|R5 pause| S13[mums-pause-execution<br/>PAUSE-NOW]
    Hermes -->|R5 resume| S14[mums-resume-execution<br/>RESUME-RISKED]

    S6 --> Matrix[Matrix !mums-digest]
    S7 --> Matrix
    S12 --> Incidents[Matrix !mums-incident]
    S13 --> M01_Risk[RiskPortfolio]
    S14 --> M01_Risk
```

---

## Tier-3 Meta-Oversight detail (105 agents / 21 crews — 12 governance + 9 trading-ops sub-plane)

> **2026-07-26 note:** the 9 trading-ops crews (M-13..M-21) are added in v0.2-megalodon-45. The detail subgraph below still shows the original 12-crew roster; the 9 new crews are documented in `MUMS_AGENT_ROSTER_PLAN.md` §16 and listed in the high-level diagram above.

```mermaid
graph TB
    subgraph "M-01 RiskPortfolio (11 agents) - Owns R4 veto chain"
        M01_CRO[CRO<br/>gatekeeper heavy]
        M01_State[PortfolioRiskStateCurator<br/>worker heavy]
        M01_Limit[LimitEnforcer<br/>owner heavy]
        M01_DD[DrawdownWatchdog<br/>worker heavy]
        M01_Corr[CorrelationWatchdog<br/>worker heavy]
        M01_Liq[LiquidityWatchdog<br/>worker heavy]
        M01_KS[KillSwitchOperator<br/>owner heavy]
        M01_Rpt[RiskReportDrafter<br/>reporter standard]
        M01_Veto[RiskVetoCoSigner<br/>veto_cosigner heavy]
        M01_Crisis[CrisisModeActivator<br/>owner heavy]
        M01_PM[PostMortemAuthor<br/>reporter heavy]
    end

    subgraph "M-02 ComplianceSecurity (11 agents) - Owns audit cosign"
        M02_CSO[CSO<br/>gatekeeper heavy]
        M02_Policy[PolicyVersionCurator<br/>worker]
        M02_Vault[CredentialVaultCustodian<br/>owner heavy]
        M02_AuditChain[ApprovalChainAuditor<br/>worker]
        M02_Perm[PermissionMatrixCurator<br/>worker standard]
        M02_Gate[ApprovalWorkflowGatekeeper<br/>gatekeeper heavy]
        M02_Pre[TransactionPreflightAuditor<br/>worker heavy]
        M02_Sign[AuditChainSigner<br/>owner heavy]
        M02_Inc[IncidentPostureLead<br/>gatekeeper heavy]
        M02_Reg[RegulatoryChangeWatcher<br/>worker]
        M02_Rpt[ComplianceReporter<br/>reporter standard]
    end

    subgraph "M-06 ExecutionDesk (11 agents) - Owns R4"
        M06_HOE[HeadOfExecution<br/>gatekeeper heavy]
        M06_Route[LiveOrderRouter<br/>owner heavy]
        M06_Broker[BrokerOrderOperator<br/>owner heavy]
        M06_Hummingbot[HummingbotOperator<br/>owner heavy]
        M06_MT5[MT5OrderOperator<br/>owner heavy]
        M06_Alpaca[AlpacaOrderOperator<br/>owner heavy]
        M06_IBKR[IBKROrderOperator<br/>owner heavy]
        M06_Adapter[ExchangeAdapterCurator<br/>owner standard]
        M06_Lat[ExecutionLatencyMonitor<br/>worker]
        M06_Rpt[ExecutionPostTradeReporter<br/>reporter standard]
        M06_Inv[ExecutionFailureInvestigator<br/>worker heavy]
    end

    M01_CRO -.->|cosign| M02_CSO
    M01_CRO -.->|cosign| M06_HOE
    M02_CSO -.->|cosign| M06_HOE
    M02_Sign -.->|sign| M01_Veto
    M06_Broker -.->|R4| Brokers[Brokers]
    M06_Hummingbot -.->|R4| Hummingbot[Hummingbot]
    M06_MT5 -.->|R4| MT5[MT5]
```

---

## Tier-2 Cross-Domain detail (108 agents / 12 crews)

> **2026-07-26 note:** C-07..C-12 (OptionsTrading, DerivativesArbitrage, VenueRouting, PersonaStrategy, FundingLiquidity, AlpacaArena) are added in v0.2. They share the 108-agent pool with the original C-01..C-06 via re-distribution. Detail below shows the original 6 crews.

```mermaid
graph LR
    subgraph "C-01 TradeDeskOrchestrator (18 agents)"
        C01_PG[PolicyGatekeeper<br/>gatekeeper]
        C01_FD[ForecastDirector<br/>gatekeeper]
        C01_HOE[HeadOfExecution<br/>gatekeeper]
        C01_TIR[TradeIntentsRouter<br/>worker]
        C01_VS[VenueSelector<br/>worker]
        C01_SE[SlippageEstimator<br/>worker]
        C01_OS[OrderSizer<br/>worker]
        C01_CA[CrossVenueArbScout<br/>worker]
        C01_TW[TWAPOrchestrator<br/>worker]
        C01_VW[VWAPOrchestrator<br/>worker]
        C01_FA[FundingArbitrageScout<br/>worker]
        C01_PLM[PositionLifecycleManager<br/>worker]
        C01_SS[SessionStateCurator<br/>worker]
        C01_HED[HandoffToExecutionDesk<br/>owner]
        C01_PTR[PostTradeReporter<br/>reporter]
        C01_HB[HeartbeatOperator<br/>heartbeat]
        C01_DPM[DailyPostMortemDrafter<br/>reporter]
        C01_WSR[WeeklyStrategyReviewer<br/>reporter]
    end

    subgraph "C-02 QuantResearch (18 agents)"
        C02_IE[IndicatorEngineer]
        C02_BD[BacktestDesigner]
        C02_SAE[StatisticalArbitrageEngineer]
        C02_MR[MeanReversionModeler]
        C02_MOM[MomentumModeler]
        C02_VM[VolatilityModeler]
        C02_FEA[FactorExposureAnalyst]
        C02_CM[CorrelationMapper]
        C02_RF[RegimeFitter]
        C02_FE[FeatureEngineer]
        C02_WFV[WalkForwardValidator<br/>heavy]
        C02_MC[MonteCarloSimulator<br/>heavy]
        C02_PO[ParameterOptimizer<br/>heavy]
        C02_DD[DriftDetector]
        C02_ADA[AlphaDecayAuditor]
        C02_SDC[SyntheticDataCurator]
        C02_LVC[LibraryVersionCurator]
        C02_RG[ReproducibilityGuard<br/>gatekeeper heavy]
    end

    C01_PG -.->|cosign| C02_FE
    C01_FD -.->|aggregate| C02_RF
    C01_VS -.->|liquid data| C02_CM
    C01_HED -.->|handoff| M06_HOE
```

---

## Tier-1 Foundation detail (108 agents / 12 crews)

> **2026-07-26 note:** F-10..F-12 (OnchainFlow, TradFiVenue, QuantMath) are added in v0.2. They share the agent pool with the original F-01..F-09 via re-distribution. Detail below shows the original 9 crews.

```mermaid
graph LR
    subgraph "F-01 MarketDataCrew (9 agents)"
        F01_OBA[OrderBookAnalyst]
        F01_CH[CandleHistorian]
        F01_TLW[TickerLivenessWatch<br/>heartbeat]
        F01_FRM[FundingRateMonitor]
        F01_BSS[BasisSpreadScout]
        F01_SPS[StablecoinPegSentinel]
        F01_CEPC[CrossExchangePriceConsolidator]
        F01_LFM[LiquidityFragmentMapper]
        F01_EHW[ExchangeHealthWatcher<br/>reporter]
    end

    subgraph "F-02 SentimentIntelligence (9 agents)"
        F02_TSR[TwitterSentimentReader]
        F02_RSR[RedditSentimentReader]
        F02_NSR[NewsSentimentReader]
        F02_WWW[WhaleWalletWatcher]
        F02_MWS[MempoolWhaleSpotter]
        F02_FGC[FearGreedCurator]
        F02_GTS[GoogleTrendsScout]
        F02_GER[GeopoliticalEventReader]
        F02_CSSF[CrossSourceSentimentFuser<br/>reporter]
    end

    subgraph "F-04 CryptoResearch (9 agents)"
        F04_OFS[OnchainFlowScout]
        F04_TR[TokenomicsReader]
        F04_PF[ProtocolFundamentals]
        F04_SDW[StablecoinDepegWatcher]
        F04_BAW[BridgeActivityWatcher]
        F04_DLM[DeFiLiquidityMapper]
        F04_VHM[ValidatorHealthMonitor]
        F04_TUC[TokenUnlockCalendarCurator]
        F04_SHB[SectorHeatmapBuilder<br/>reporter]
    end

    F01_OBA -.->|price feed| C01_TIR
    F02_CSSF -.->|sentiment| C01_FD
    F04_OFS -.->|onchain| C02_FE
```

---

## Bundle → Tool flow (Sphere 3-6-9)

```mermaid
graph TB
    subgraph "Sphere 3: Data (Bundles B00, B01, B05)"
        B00[B00_market_read<br/>Sphere 3 / R0-R1]
        B01[B01_sentiment_read<br/>Sphere 3 / R0-R1]
        B05[B05_memory_read<br/>Sphere 3 / R0]
    end

    subgraph "Sphere 6: Reasoning (Bundles B02, B03, B04)"
        B02[B02_quant_read<br/>Sphere 6 / R0-R1]
        B03[B03_akel_forecast<br/>Sphere 6 / R0-R2]
        B04[B04_backtest_paper<br/>Sphere 6 / R0-R3]
    end

    subgraph "Sphere 9: Action (Bundles B07-B11)"
        B07[B07_execution_live<br/>Sphere 9 / R4]
        B08[B08_risk_veto<br/>Sphere 9 / R0-R4]
        B09[B09_compliance_security<br/>Sphere 9 / R0-R3]
        B10[B10_cockpit_comm<br/>Sphere 9 / R0-R3]
        B11[B11_swarm_admin<br/>Sphere 9 / R3-R5]
    end

    B00 -->|handoff| B02
    B01 -->|handoff| B02
    B05 -->|handoff| B06[B06_memory_write<br/>Sphere 3 / R0-R3]
    B02 -->|handoff| B04
    B03 -->|handoff| B04
    B04 -->|promote_to_live| B07
    B08 -->|veto| B07
    B09 -->|cosign| B07
    B07 -->|report| B10
    B06 -->|append| B10
    B11 -->|admin| B08
    B11 -->|admin| B09
    B11 -->|admin| B10
```

---

## Cross-Crew Activation pattern

```mermaid
graph TB
    subgraph "Agent (e.g. MUMS-A-F-01-09)"
        HomeCrew[Primary crew<br/>F-01 MarketDataCrew]
    end

    HomeCrew -->|xcrew 1| F03[TechnicalCharting<br/>F-03]
    HomeCrew -->|xcrew 2| C02[QuantResearch<br/>C-02]
    HomeCrew -->|xcrew 3| C06[RiskModeling<br/>C-06]

    F03 -->|intersect bundle| Effective[F-01 bundles ∩ F-03 allowed]
    C02 -->|intersect bundle| Effective2[F-01 bundles ∩ C-02 allowed]
    C06 -->|intersect bundle| Effective3[F-01 bundles ∩ C-06 allowed]

    Effective --> Tools[Effective tool set:<br/>get_current_price<br/>get_historical_candles<br/>analyze_orderbook_imbalance]
```

---

## Roster invariants visualization

```mermaid
graph LR
    subgraph "27 / 321 / 963 Numerology"
        I1[27 super-crews]
        I2[321 home agents]
        I3[963 activation slots]
    end

    I1 -->|9+6+12| F[Tier-1<br/>9 crews × 9 agents = 81]
    I1 --> C[Tier-2<br/>6 crews × 18 agents = 108]
    I1 --> M[Tier-3<br/>12 crews × 11 agents = 132]

    F --> Total[81]
    C --> Total2[108]
    M --> Total3[132]

    Total --> Grand[81+108+132 = 321]
    Total2 --> Grand
    Total3 --> Grand

    Grand --> Slots[321 × 3 = 963 max]
```

---

## Data flow: from operator to execution

```mermaid
sequenceDiagram
    participant Op as Operator (Hermes)
    participant M12 as M-12 HermesExternalOrchestrator
    participant KB as KB Layer (Spherion/Elastic)
    participant F01 as F-01 MarketDataCrew
    participant C01 as C-01 TradeDeskOrchestrator
    participant M01 as M-01 RiskPortfolio
    participant M02 as M-02 ComplianceSecurity
    participant M06 as M-06 ExecutionDesk
    participant Broker as Broker (Binance/etc)

    Op->>M12: /mums-emergency-stop co_sign="MUM-STOP"
    M12->>M12: validate clearance, co-sign keyword
    M12->>M12: MUMS-A-M-12-06 KillSwitchReceiver engaged
    M12->>Broker: cancel open orders
    M12->>Op: ack kill-switch engaged

    Op->>M12: /mums-daily-digest (08:30 cron)
    M12->>KB: load 19 KBs
    M12->>F01: query market data
    F01-->>M12: prices, volumes, depth
    M12->>C01: aggregate trade intent
    C01->>M01: risk veto check
    M01->>M02: compliance cosign check
    M01-->>C01: PASS / VETO
    M02-->>C01: PASS / VETO
    C01->>M06: handoff (if both PASS)
    M06->>Broker: place order
    Broker-->>M06: fill confirmation
    M06-->>C01: post-trade attribution
    C01-->>M12: digest data
    M12-->>Op: matrix message
```

---

## How to view this file

- **GitHub / GitLab:** renders Mermaid in Markdown preview automatically
- **VS Code:** install "Markdown Preview Mermaid Support" extension
- **GitBook / Docusaurus:** use mermaid plugin
- **Command-line:** `npx -p @mermaid-js/mermaid-cli mmdc -i MUMS_SWARM_TOPOLOGY.md -o topology.svg`
- **Online:** paste into https://mermaid.live/

---

## See also

- `MUMS_AGENT_ROSTER_PLAN.md` — detailed plans (27/321/963 baseline + 45/321/963 v0.2 expansion §16)
- `MUMS_CAPABILITY_BUNDLES.yaml` — 12 bundles
- `MUMS_BUNDLE_TOOL_MAP.yaml` — bundle→tool mapping
- `MUMS_HERMES_SKILL_SHEETS.md` — 40 operator skills
- `MUMS_XCREW_ACTIVATIONS.yaml` — 758 cross-crew slots
- `MUMS_OPERATOR_ONBOARDING.md` — operator quick-start