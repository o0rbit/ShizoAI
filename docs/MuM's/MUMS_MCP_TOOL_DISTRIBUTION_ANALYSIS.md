# MuM's MCP Tool-Verteilungsanalyse — Trading Stack
Status: Konzept-/Designanalyse für Megalodon → MuM's, basierend auf statischer Repo-Inventur und `mcphub/assets/mcp_settings.json` ohne Secret-Ausgabe.
Ziel: Vor dem Definieren der 321 Agents die Tool-Oberfläche in Risiko-Klassen, Owner-Crews und Delegationsregeln zerlegen.
## 1. Kurzfazit
- Ja: die trading-relevanten MCP-Server wurden jetzt gezielt analysiert; nicht alle 44 mcphub-Server, sondern die Trading-/Cockpit-/Memory-/Search-/Observability-Schicht.
- Statischer Kernbefund: allein `tradeus` hat ca. **110** direkt erkennbare Tools in 20 Kategorien. `terra` hat nach Server-Tool-Definition aktuell **108** Tool-Defs, obwohl der Kommentar noch `total: 73` sagt. `shizoai` hat ca. **72**, `spherion` **44**, `trading-mcp` mindestens **46** direkt erkennbare Tools plus einzelne Server mit anderer Registrierung.
- Die Tool-Surface bleibt wahrscheinlich **unter 1000 Trading-relevanten Tools**, aber sie ist groß genug, dass breite Tool-Listen pro Agent sofort gefährlich werden. MuM's darf daher nicht Agent-first gebaut werden, sondern **Capability-/Owner-first**.
- Design-Regel: Ein Agent bekommt nie “alle Trading Tools”. Er bekommt 1–3 Capability-Slices und ruft riskante Aktionen über Owner-Crews/Handoffs auf.

## 2. Scope: geprüfte Server und Tool-Oberflächen
| mcphub | Rolle | Repo-Pfad | Tool-Befund | MuM's Konsequenz |
|---|---|---|---:|---|
| 02-akel | Akel forecast/fusion/signals | addons/use/akel | MCP configured; tool surface not decorator-style in static pass | Forecast-only; no execution ownership |
| 03-alphaarena | Trading-MCP competition arena | addons/auto/trading-mcp/build/alphaarena | 6 HTTP tool endpoints | Paper arena / benchmark only |
| 05-broker | Trading-MCP broker bridge | addons/auto/trading-mcp/build/broker | 5 tools | ExecutionDesk only for order/cancel; Risk read account/positions |
| 10-geopolitical | Geo/macro events | addons/auto/trading-mcp/build/geopolitical | 3 tools | Macro research read-only |
| 14-hummingbot | Hummingbot bot control | addons/auto/hummingbot + tradeus wrappers | 8 tradeus wrapper tools; external hummingbot_mcp package behind SSE | ExecutionDesk owns bot ops; Research read snapshot only |
| 21-mt5 | MetaTrader5 TradFi | via tradeus tradfi wrapper | 8 tools | ExecutionDesk owns order/modify/close; Technical read candles/symbols |
| 23-nodeeditor | Strategy workflow graph | addons/auto/trading-mcp/build/nodeeditor | 6 tools | StrategyLab owns save/replay/delete; Research read workflows |
| 26-paper-venue | Paper venue | addons/auto/trading-mcp/build/papervenue | server present; static tool list not detected | Paper-only execution sandbox |
| 27-personas | Personas + Akel bridge | addons/auto/trading-mcp/build/personas | 7 tools | Research/persona activation controlled by Orchestrator |
| 30-quantlib | QuantLib analytics | addons/auto/trading-mcp/build/quantlib | 19 tool registrations detected | Quant/Risk read-analysis only |
| 31-rsshub | RSS/news ingestion | addons/sys/rsshub | MCP configured; repo has smoke/compose, no local Python tool defs | Research/news ingestion owner only |
| 32-searxng | Meta-search + URL reader | addons/sys/searxng + mcphub command | 4 exposed search/read tools in current Hermes namespace | Broad read-only research; no execution |
| 33-sentiment | Trading-MCP sentiment | addons/auto/trading-mcp/build/sentiment | server present; static pass inconclusive | Sentiment research read-only |
| 34-shizoai | Crew/agent cockpit/importer | addons/agent/shizoai-react | 72 static MCP/API tools detected | SwarmAdmin/Importer only; not trading execution |
| 36-spherion | Trading memory/galaxy | addons/use/spherion | 44 MCP tools detected | MemoryCartographer owns writes; most crews read/search only |
| 39-tradeus | Main trading cockpit MCP | addons/auto/tradeus/build/mcp/app | 110 static tools across 20 categories | Core risk/execution boundary |
| 41-voicebox | Voice/audio cockpit | addons/ai/voicebox | 4 tools | Cockpit I/O only; never trading execution |
| 08-elasticsearch | Search index | addons/sys/elastic | MCP configured; no local tool defs | SearchOps owns write/index; Research query-only |
| 12-grafana | Observability/alerts/incidents | external Grafana MCP command | Large tool surface: dashboards, alerts, Loki, Prometheus, OnCall, incidents | Observability owns dashboards/query; Incident create requires human-confirmation |
| 13-hermes | Hermes agent control | addons/agent/hermes | 9 tools | Operator/Admin only; never inside autonomous trading agents |
| 18-matrix | Matrix cockpit | addons/matrix/matrix-mcp | 15 documented tools; 18 exposed in current namespace | CockpitComms owns writes; crews post via Orchestrator |
| 20-minio | Object store | mcphub configured | MCP configured; not statically inspected | ArtifactStore owner; append/archive only |
| 29-postgresql | DB access | mcphub configured | MCP configured; not statically inspected | DataOps owner; no broad SQL to agents |

## 3. Quantitativer Tool-Surface-Snapshot
| Server | erkannte Tools | Read/Analyse | Write/Execute-Heuristik | Unknown/Manuell prüfen | Hinweis |
|---|---:|---:|---:|---:|---|
| tradeus | 110 | 74 | 24 | 12 | statisch aus Decorators/Registrierung; Unknown nicht automatisch freigeben |
| trading-mcp | 46 | 16 | 9 | 21 | statisch aus Decorators/Registrierung; Unknown nicht automatisch freigeben |
| terra | 108 | 58 | 24 | 26 | TOOL_DEFS aus server.py; Kommentar total:73 ist stale |
| spherion | 44 | 24 | 11 | 9 | statisch aus Decorators/Registrierung; Unknown nicht automatisch freigeben |
| shizoai | 72 | 27 | 34 | 11 | statisch aus Decorators/Registrierung; Unknown nicht automatisch freigeben |
| voicebox | 4 | 2 | 2 | 0 | statisch aus Decorators/Registrierung; Unknown nicht automatisch freigeben |
| hermes | 9 | 4 | 3 | 2 | statisch aus Decorators/Registrierung; Unknown nicht automatisch freigeben |
| searxng | 4 | 4 | 0 | 0 | aktuelle Hermes/mcphub Surface: search/read |
| matrix-mcp | 15–18 | 11 | 4–7 | 0 | README nennt 15; aktuelle Namespace zeigt 18 inkl. room admin |
| grafana | 60+ | viele | wenige aber kritisch | manuell | Alerts/Incidents/Dashboards mutieren; nur Observability/Incident owner |
| elastic/rsshub/postgresql/minio | n/a | n/a | n/a | n/a | MCP configured, separat live zu enumerieren; in MuM's nur Owner-Slices |

## 4. Tradeus: 20 Tool-Kategorien und primäre Owner-Crews
| Kategorie | Tools | Beispiele | Primärer Owner | Freigabe-Regel |
|---|---:|---|---|---|
| `analysis` | 6 | `analyze_dynamic_trend, check_mtf_alignment, calculate_stat_arb, run_strategy_backtest, get_top_historical_strategies` | TechnicalCharting + StrategyBacktest | Capability-sliced; Unknown vor Agent-Zuweisung manuell prüfen |
| `crosschain_arbitrage` | 5 | `get_crosschain_prices, find_bridge_arbitrage, estimate_bridge_time_and_fees, execute_crosschain_swap, get_all_crosschain_opportunities` | CrossChainResearch + ExecutionDesk for execute_* only | Capability-sliced; Unknown vor Agent-Zuweisung manuell prüfen |
| `execution` | 5 | `place_smart_order, execute_twap_strategy, calculate_best_execution_route, execute_cross_exchange_arbitrage, execute_dex_web3_swap` | ExecutionDesk | Write nur ExecutionDesk nach Risk+Compliance Gate; Read an Research delegierbar |
| `execution_algos` | 5 | `execute_twap_order, execute_vwap_order, get_execution_quality_report, list_active_execution_orders, cancel_execution_order` | ExecutionDesk | Write nur ExecutionDesk nach Risk+Compliance Gate; Read an Research delegierbar |
| `external` | 4 | `check_fear_and_greed, read_knowledge_wiki, write_knowledge_wiki, list_wiki_topics` | KnowledgeOps | Capability-sliced; Unknown vor Agent-Zuweisung manuell prüfen |
| `funding` | 8 | `calculate_funding_apy, analyze_funding_opportunity, compare_exchanges, find_funding_arbitrage, calculate_funding_position` | FundingArbCrew + ExecutionDesk for execute_* only | Capability-sliced; Unknown vor Agent-Zuweisung manuell prüfen |
| `hummingbot` | 8 | `hummingbot_status, hummingbot_list_accounts, hummingbot_active_bots, hummingbot_list_portfolio, hummingbot_portfolio_value_usd` | ExecutionDesk | Write nur ExecutionDesk nach Risk+Compliance Gate; Read an Research delegierbar |
| `infrastructure` | 4 | `check_system_status, get_full_market_setup, ingest_historical_data, get_stored_data_summary` | PlatformOps/DataOps | Capability-sliced; Unknown vor Agent-Zuweisung manuell prüfen |
| `market_data` | 3 | `get_current_price, get_historical_candles, analyze_orderbook_imbalance` | MarketDataCrew / TechnicalCharting | Read/Analyse breit, Write/Log nur Owner |
| `mev_protection` | 4 | `scan_for_sandwich_attacks, get_gas_price_estimate, simulate_transaction_outcome, route_via_private_mempool` | MEVSecurity | Gated owner-only; publish/route/reset nie an Research |
| `mqtt_bridge` | 4 | `mqtt_health, mqtt_recent_events, mqtt_publish, mqtt_tail` | MeshOps/ExecutionDesk gated | Gated owner-only; publish/route/reset nie an Research |
| `onchain` | 5 | `get_onchain_balance, scan_pending_whales, check_contract_mempool_traffic, scan_protocol_tvl, scan_highest_yield_pools` | OnchainWhaleWatch | Read/Analyse breit, Write/Log nur Owner |
| `options` | 6 | `price_option_black_scholes, calculate_greens, get_options_chain, analyze_covered_call, suggest_options_strategy` | OptionsQuant | Read/Analyse breit, Write/Log nur Owner |
| `regime` | 3 | `detect_market_regime, get_current_regime_confidence, list_available_regimes` | RegimeDesk | Read/Analyse breit, Write/Log nur Owner |
| `risk` | 11 | `validate_trade_risk, calculate_dynamic_stop_loss, calculate_optimal_position_size, scan_for_flash_crash, calculate_portfolio_var` | RiskPortfolio | RiskPortfolio owns veto/circuit; Execution darf Risk nicht überschreiben |
| `sentiment` | 1 | `check_retail_sentiment` | RetailSentiment | Read/Analyse breit, Write/Log nur Owner |
| `social_sentiment` | 9 | `analyze_combined_sentiment, get_alpha_score, whale_alert, compare_tokens, analyze_google_trends` | SentimentIntelligence | Read/Analyse breit, Write/Log nur Owner |
| `tradfi` | 8 | `execute_tradfi_order, switch_tradfi_account, modify_tradfi_position, close_tradfi_position, get_tradfi_account_state` | ExecutionDesk + TechnicalCharting(read) | Write nur ExecutionDesk nach Risk+Compliance Gate; Read an Research delegierbar |
| `wallet_manager` | 7 | `get_wallet_balance, get_wallet_portfolio, get_token_balance, get_transaction_history, calculate_wallet_risk` | WalletRisk | Capability-sliced; Unknown vor Agent-Zuweisung manuell prüfen |
| `yield_farming` | 4 | `scan_yield_opportunities, calculate_impermanent_loss, get_pool_composition, estimate_yield_farming_returns` | DeFiYieldResearch | Read/Analyse breit, Write/Log nur Owner |

## 5. Trading-MCP: Subserver-Slices
| Subserver | Tools erkannt | Beispiele | Owner-Crew | Regel |
|---|---:|---|---|---|
| `alphaarena` | 6 | `arena_list_competitions, arena_create_competition, arena_list_bots, arena_register_bot, arena_start_competition, arena_get_leaderboard` | StrategyBacktest/PaperArena | Paper-only; Competition start nicht live execution |
| `broker` | 5 | `broker_list, broker_account, broker_positions, broker_order, broker_cancel` | ExecutionDesk + RiskPortfolio(read) | `broker_order`/`broker_cancel` nur ExecutionDesk mit ticket+approval |
| `geopolitical` | 3 | `geo_events, geo_maritime, geo_browse` | MacroResearch | Read-only macro/context |
| `nodeeditor` | 6 | `nodes_workflows, nodes_get, nodes_save, nodes_replay, nodes_delete, nodes_runs` | StrategyLab | save/delete/replay owner-only; read workflows für Research |
| `personas` | 7 | `list_personas, activate_persona, analyze, compare, akel_list_signals, akel_list_forecasts, akel_record_feedback` | TradeDeskOrchestrator | Persona activation controlled; Akel feedback append-only |
| `quantlib` | 19 | `ql_bond_price, ql_bond_cashflow_schedule, ql_build_yield_curve_from_deposits_swaps, ql_discount_factor, ql_forward_rate, ql_barrier_option_price, ql_asian_option_price` | QuantResearch/RiskModeling | Read/analytics; keine Ordertools |

## 6. 3-6-9 Capability-Zonen für MuM's
### 3 — Raum / Data Plane
- Zweck: Weltbeobachtung, Datenaufnahme, Suche, Speicherung, Indexierung.
- Server: searxng, rsshub, elastic, postgresql-read, minio-read, spherion-search, grafana-query, tradeus market_data/onchain/sentiment.
- Agent-Regel: breite Leserechte erlaubt; keine Writes außer dedizierte Archiv-/Index-Owner.
### 6 — Work/Bewusstsein / Reasoning Plane
- Zweck: Forecast, Backtest, Regime, QuantLib, Akel, Terra, StrategyLab, NodeEditor, ShizoAI importer.
- Server: akel, terra, quantlib, alphaarena, paper-venue, nodeeditor, shizoai, spherion memory writes.
- Agent-Regel: Simulation und Bewertung ja; Promotion/force/rollback/save/delete nur Owner-Crews.
### 9 — Natur/Zeit/Kausalität / Action Plane
- Zweck: echte irreversible oder marktnahe Aktionen.
- Server/Kategorien: tradeus execution/execution_algos/tradfi/hummingbot/funding execute/crosschain execute/broker order/mqtt publish/matrix send/grafana incident.
- Agent-Regel: Default deny. Nur ExecutionDesk, RiskPortfolio, ComplianceSecurity, CockpitComms, ObservabilityIncident dürfen mutieren — und nur mit Audit-Ticket.

## 7. Empfohlene Tool-Bundles statt Tool-Listen pro Agent
| Bundle | Enthält | Nicht enthalten | Ziel-Crews |
|---|---|---|---|
| `B00_market_read` | tradeus market_data, searxng search/read, rsshub feeds, grafana query, elastic query | orders, writes, incident create | MarketData, TechnicalCharting, MacroResearch |
| `B01_sentiment_read` | tradeus social_sentiment/sentiment, rsshub, searxng, geopolitical | execute_funding, broker_order, mqtt_publish | SentimentIntelligence, NewsDesk |
| `B02_quant_read` | quantlib, tradeus options/regime/risk calculations, terra backtest read | force_promote, order/cancel | QuantResearch, RiskModeling |
| `B03_akel_forecast` | akel/personas akel_list*, terra mesh_predict/get_predictions | orders, bot control | AkelForecast, CausalMesh |
| `B04_backtest_paper` | terra backtest/arena/alphaarena/paper venue, nodeeditor read/replay | live broker/tradfi/dex execution | StrategyBacktest, PaperArena |
| `B05_memory_read` | spherion search/galaxy_get/bubble_get, minio read | bubble_create/update/delete except MemoryCartographer | All research crews |
| `B06_memory_write` | spherion bubble_create/update/link, minio put archive | trade execution | MemoryCartographer, JournalAudit |
| `B07_execution_live` | tradeus place/execute/cancel, broker_order/cancel, mt5/tradfi order, hummingbot bot ops | risk veto override, compliance override | ExecutionDesk only |
| `B08_risk_veto` | tradeus risk/circuit/position validation, grafana alerts read | orders except emergency close via policy | RiskPortfolio |
| `B09_compliance_security` | MEV protection, audit append, kill-switch checks, policy KB | normal order routing | ComplianceSecurity/MEVSecurity |
| `B10_cockpit_comm` | matrix send/create/invite/topic, voicebox speak/transcribe | trading execution | CockpitComms |
| `B11_swarm_admin` | shizoai crew/agent/task/template importer, hermes status/list only | agent_shell/hermes_execute unless human admin | SwarmAdmin/Importer |

## 8. Owner/Handoff-Regeln für die 321 Agents
1. Jeder der 321 Home-Agents bekommt maximal ein Primary Bundle und höchstens zwei Secondary Read-Bundles.
2. Kein Research-Agent bekommt `B07_execution_live`, `broker_order`, `broker_cancel`, `mqtt_publish`, `execute_*`, `place_*`, `close_*`, `modify_*`, `switch_*`.
3. Cross-Crew-Aktivierung bedeutet nicht Cross-Tool-Freigabe. Wenn derselbe Agent in drei Crews aktiviert ist, gilt die strengste Tool-Policy der aktuellen Crew.
4. RiskPortfolio und ComplianceSecurity sind keine Beratungs-Crews, sondern Gate-Crews: sie können vetoen, aber Execution nicht stillschweigend auslösen.
5. Jede Action-Plane-Ausführung braucht: Signal-ID, Forecast/Backtest-Referenz, Risk-Check, Compliance-Check, Audit-Append, Kill-Switch-Status.
6. Matrix/Voicebox sind Cockpit-I/O, nicht Trading-Authority. Chat-Befehl ≠ Ausführung ohne Policy-Kette.
7. ShizoAI/Hermes Tools bleiben Admin-/Importer-Tools. Autonome Trading-Agents dürfen keine Agents umschreiben oder Shell-Kommandos ausführen.

## 9. Konkrete nächste Artefakte
- `MUMS_CAPABILITY_BUNDLES.yaml`: maschinenlesbare Definition der Bundles B00–B11.
- `MUMS_AGENT_ROSTER_PLAN.md`: 321 Agent-IDs, je Primary Bundle + Secondary Bundles + 3 Crew-Aktivierungen.
- `MUMS_TOOL_OWNERSHIP_MATRIX.csv`: Tool/Kategorie → owner crew → read crews → write allowed? → approval chain.
- `crews-new/` Expansion nicht direkt 321 Agent-Dateien schreiben; erst 27 Super-Crew Templates + Validator erweitern.

## 10. Offene Prüfpunkte vor endgültiger Agent-Generierung
- Live mcphub `tools/list` je Server ziehen, um statische Lücken zu schließen: Akel, RSSHub, Elasticsearch, PostgreSQL, MinIO, Grafana, PaperVenue, Sentiment.
- Terra `server.py` Kommentar `total: 73` gegen runtime `len(TOOL_DEFS)` prüfen; statisch sind 108 Tuple-Namen erkennbar.
- Tradeus Unknown-Heuristik manuell klassifizieren, bevor daraus Agent-Tools werden.
- Für write/execute Tools Killswitch-/Approval-Kette gegen aktuelle Container-Version live validieren, bevor MuM's paper/live aktiviert wird.

---
Verifikation dieser Analyse: repo-statische Inventur, keine Secrets ausgegeben, keine Container/Compose-Änderung, keine Crew-Dateien überschrieben.
