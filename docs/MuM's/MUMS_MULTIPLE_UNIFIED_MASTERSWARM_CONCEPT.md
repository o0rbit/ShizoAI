# MuM's — Multiple-unified-Master'Swarm

**Ziel:** Weiterentwicklung von Helges `Megalodon`-Set zu einem importer-fähigen, auditierbaren und tool-minimalen Master-Swarm für das gesamte o0rb.code-Trading-System.

**Arbeitsname:** `MuM's` / `MUMS` — Multiple-unified-Master'Swarm  
**Basis:** `addons/agent/shizoai-react/assets/megalodon/`  
**Zielgröße:** exakt **321 Home-Agents** in **27 Super-Crews**, mit maximal **963 Aktivierungs-Slots** durch 3-fache Crew-Zuordnung pro Agent.  
**Leitbild:** 3-6-9 als Betriebsgeometrie: 3 Sphären, 6 Gating-Prinzipien, 9 Tageszyklen.

---

## 0. Warum MuM's?

Megalodon ist bereits ein sauberer erster Kern:

- 11 Crew-Dateien
- 53 Agents
- 66 Tasks
- 152 eindeutige Tool-Slots
- 11 Knowledge-Dateien
- Validator-Status: PASS

Das Problem ist nicht, dass Megalodon zu klein gedacht wurde. Das Problem ist, dass das o0rb.code-Trading-System inzwischen eher ein **Ökosystem** als eine einzelne Trading-App ist:

- `tradeus`: Trading-Cockpit, Risk, Portfolio, Bots, Execution, Audit
- `hummingbot`: Bot-Orchestrierung, Market Making, Arbitrage, aktive Orders
- `trading-mcp`: Broker, QuantLib, Personas, Sentiment, Geopolitics, NodeEditor, AlphaArena, PaperVenue
- `akel`: Forecasting, Training, Drift, ML-Decision Support
- `terra`: Event-/Motte-/Webhook-/Knowledge-Pipeline
- `rsshub`: Feed-Universum und Source-Aktivierung
- `searxng` + `chromium`: Deep Research + Browser-Verifikation
- `elastic`: Dokument-, Code- und Evidence-Suche
- `spherion`: 3D Knowledge Graph / Bubbleverse / semantischer Kontext
- `matrix-synapse`: Cockpit, Räume, Operator-Kommunikation, Alerts
- `mcphub`: einheitliche Tool-Schicht
- `hermes-agent`, `dify`, `shizoai-react`: Agentic Control Plane
- `voicebox`, `whisper`, `alltalk`: Voice-Loop / Audio-Operator-Interface
- `grafana`, `postgresql`, `minio`: Observability, Audit, Evidence Storage

MuM's soll dieses System nicht mit einem einzigen Monster-Agenten steuern, sondern mit einem **torusartigen Rollenfeld**: viele kleine, streng zuständige Agents, die über Home-Crews stabil verankert sind und über Aktivierungs-Crews temporär in andere Crews hineingezogen werden können.

---

## 1. 3-6-9 Betriebsprinzip

### 3 Sphären

| Sphäre | Bedeutung | Systemfunktion | Agent-Zahl |
|---|---|---|---:|
| **3 — Raum** | Markt-/Daten-/Infrastruktur-Raum | Was existiert? Wo liegen Daten, Tools, Märkte, Quellen, Venues? | 107 |
| **6 — Work / Bewusstsein** | Entscheidung, Arbeit, Ausführung | Was tun wir? Welche These, welcher Trade, welche Order, welcher Bot? | 107 |
| **9 — Natur / Zeit / Kausalität** | Feedback, Zeit, Resilienz, Lernen | Was passiert danach? Was lernen wir? Was kippt? Was heilt? | 107 |
| **Summe** |  |  | **321** |

### 6 Gating-Prinzipien

Jeder Agent, jede Crew und jede Default-Task muss diese Gates kennen:

1. **Scope Gate** — ist der Intent erlaubt? Keine Memecoin-Pump-Mechanik, kein Wallet-Copying, kein ungeprüfter Contract, kein Sports-Betting.
2. **Evidence Gate** — gibt es belastbare Daten, Quellen, Lineage und Zeitstempel?
3. **Risk Gate** — Positionsgröße, Drawdown, Korrelation, Liquidität, Stop/Exit und Kill-Switch geprüft?
4. **Compliance Gate** — Venue, Wallet, Credential, Jurisdiktion und Auditfähigkeit geprüft?
5. **Execution Gate** — nur ExecutionDesk-nahe Agents dürfen state-changing Order-/Bot-/Broker-Tools besitzen.
6. **Journal Gate** — jede Entscheidung erzeugt einen append-only Event mit Evidence-Link.

### 9 Tageszyklen

MuM's läuft nicht als diffuses Dauerrauschen, sondern als 9 wiederholbare Betriebszyklen:

| Zyklus | Name | Primärer Output |
|---:|---|---|
| 1 | Dawn Intake | Night-watch Summary, offene Alerts, Kill-Switch State |
| 2 | Market Map | Marktregime, Volatilität, Korrelation, Liquidität |
| 3 | Source Harvest | News/RSS/Research/Onchain/Event Intake |
| 4 | Thesis Forge | Long/Short/No-Trade Hypothesen mit Gegenargumenten |
| 5 | Quant Crucible | Charting, Forecast, Backtest, Stress, Walk-forward |
| 6 | Risk Court | PASS/REVISE/REJECT inkl. Limits und Sizing |
| 7 | Execution Window | Dry-run, Route, Venue, Slippage, Paper/Live Gate |
| 8 | Audit Freeze | Journal, Evidence, Spherion/Elastic/Postgres/MinIO Sync |
| 9 | Causal Review | Post-Mortem, Drift, Crew-Reweighting, Knowledge Updates |

---

## 2. Der harte Designentscheid: 321 Home-Agents, 963 Aktivierungs-Slots

**Home-Agent** bedeutet: Der Agent gehört genau einer Home-Crew. Dort wird er versioniert, importiert, auditiert und validiert.

**Aktivierungs-Slot** bedeutet: Derselbe Agent kann in bis zu zwei weiteren Crews als `borrowed`, `reviewer`, `veto`, `witness` oder `operator` aktiviert werden.

Damit entsteht:

- 321 eindeutige Agentenidentitäten
- 321 Primary/Home-Slots
- 321 Secondary/Cross-Crew-Slots
- 321 Tertiary/Review- oder Emergency-Slots
- **963 Gesamt-Aktivierungen**

Das ist die saubere Umsetzung der 3-6-9-Idee: 321 vorwärts als strukturierter Schwarm, 963 rückwärts als Resonanzfeld.

### Slot-Regeln

| Slot | Bedeutung | Darf Tools besitzen? | Darf schreiben? |
|---|---|---|---|
| `home` | Eigentümer-Crew des Agenten | Ja | Ja, aber nur gemäß Crew-Rechten |
| `borrowed` | operative Mitwirkung in anderer Crew | Nur Home-Toolset oder lesende Tools | Nein, außer explizit delegiert |
| `reviewer` | Zweitmeinung / Red Team / Gegenargument | Lesende Evidence-Tools | Nein |
| `veto` | Risk/Compliance/Kill-Switch Rolle | Veto-Tools | Ja, aber nur Veto/Kill/Audit |
| `witness` | Journal-/Audit-Beobachter | Audit query/append | Append-only |
| `emergency` | Kill-Switch / Flatten / Incident | Minimal Notfall-Tools | Nur vordefinierte Emergency-Actions |

---

## 3. 27 Super-Crews à 3 Sphären

Jede Sphäre hat 9 Super-Crews. Pro Sphäre gilt die feste Agent-Verteilung:

`13 + 12 + 12 + 12 + 12 + 12 + 12 + 11 + 11 = 107`

Über 3 Sphären ergibt das exakt:

`107 × 3 = 321`

### 3.1 Sphäre 3 — Raum: Market/Data/Infra Space

| # | Crew-Slug | Home-Agents | Primäre Addons/MCPs | Zweck |
|---:|---|---:|---|---|
| 3.1 | `market_cartography_crew` | 13 | tradeus, mt5, broker, hummingbot | Instrumente, Venues, Marktstruktur, Liquidität |
| 3.2 | `source_intake_crew` | 12 | rsshub, searxng, chromium, elastic | Feed-/Web-/Dokumenten-Ernte |
| 3.3 | `onchain_topology_crew` | 12 | tradeus, spherion, elastic | Wallets, Flows, Contract-/Bridge-Landschaft |
| 3.4 | `macro_geopolitical_map_crew` | 12 | geopolitical-mcp, rsshub, searxng | Zentralbanken, Geopolitik, Makro-Risiko |
| 3.5 | `venue_capability_crew` | 12 | broker, mt5, hummingbot, tradeus | Broker-/Venue-Fähigkeiten, Gebühren, Ordertypen |
| 3.6 | `data_mesh_curator_crew` | 12 | postgres, elastic, minio, spherion, terra | Datenkatalog, Lineage, Evidence-Normalisierung |
| 3.7 | `tool_router_registry_crew` | 12 | mcphub, shizoai, core | MCP-Inventory, Tool-Namespace, Importer-Routing |
| 3.8 | `cockpit_matrix_crew` | 11 | matrix, grafana, shizoai | Räume, Operator-Flows, Alerts, Human-in-the-loop |
| 3.9 | `voice_signal_interface_crew` | 11 | voicebox, whisper, alltalk, matrix | Voice-Intake, Audio-Alerts, Operator-Diktat |

### 3.2 Sphäre 6 — Work/Bewusstsein: Decision/Execution Work

| # | Crew-Slug | Home-Agents | Primäre Addons/MCPs | Zweck |
|---:|---|---:|---|---|
| 6.1 | `tradedesk_orchestrator_crew` | 13 | shizoai, tradeus, grafana, core | Front Door, Dispatch, Policy Envelope |
| 6.2 | `crypto_fundamental_research_crew` | 12 | rsshub, searxng, sentiment, personas | Crypto-Thesen, Tokenomics, Narrative, Gegenargumente |
| 6.3 | `forex_macro_research_crew` | 12 | mt5, geopolitical, rsshub, searxng | FX/Makro/CB-Research |
| 6.4 | `technical_charting_quant_crew` | 12 | mt5, tradeus, quantlib, akel | TA, MTF, Volatilität, Derivate, Quant-Metriken |
| 6.5 | `akel_forecast_lab_crew` | 12 | akel, tradeus, postgres | ML-Forecasts, Drift, Ablation, Evidence |
| 6.6 | `strategy_backtest_arena_crew` | 12 | nodeeditor, papervenue, alphaarena, akel | Strategien, Backtests, Paper, Turniere |
| 6.7 | `execution_desk_crew` | 12 | tradeus, broker, mt5, hummingbot | Order-Routing, Dry-run, Execution-Pläne |
| 6.8 | `risk_portfolio_court_crew` | 11 | tradeus, grafana, postgres, broker | Risk-Veto, Sizing, Exposure, Kill-Switch |
| 6.9 | `compliance_security_court_crew` | 11 | tradeus, minio, postgres, spherion | Compliance, Credential, Wallet, Audit-Veto |

### 3.3 Sphäre 9 — Natur/Zeit/Kausalität: Feedback/Resilience/Learning

| # | Crew-Slug | Home-Agents | Primäre Addons/MCPs | Zweck |
|---:|---|---:|---|---|
| 9.1 | `journal_audit_chain_crew` | 13 | postgres, minio, elastic, spherion | Append-only Journal, Evidence Freezing |
| 9.2 | `observability_incident_crew` | 12 | grafana, matrix, core, ainer | Alerts, Incidents, Runbooks, Health |
| 9.3 | `causal_postmortem_crew` | 12 | spherion, elastic, postgres | Warum passierte X? Timeline, Ursachen, Lessons |
| 9.4 | `regime_drift_watch_crew` | 12 | akel, tradeus, grafana | Marktregime, Model Drift, Strategy Decay |
| 9.5 | `treasury_settlement_crew` | 12 | tradeus, wallet, broker, minio | Treasury, Settlement, Bridges, Cash/Collateral |
| 9.6 | `bot_lifecycle_crew` | 12 | hummingbot, alphaarena, tradeus | Bot Start/Stop, Tournaments, Degradation |
| 9.7 | `knowledge_evolution_crew` | 12 | spherion, terra, elastic, shizoai | Knowledge Sheets, Bubbleverse, Importer-Updates |
| 9.8 | `redteam_adversarial_review_crew` | 11 | searxng, elastic, personas, compliance | Gegenargumente, Attacken, Failure-Mode Simulation |
| 9.9 | `operator_training_simulation_crew` | 11 | dify, hermes, matrix, shizoai | Operator-Playbooks, Simulations, Training Runs |

---

## 4. Crew-Gruppierung: 9 aktive Master-Crews pro Tageszyklus

Die 27 Super-Crews laufen nicht alle mit gleicher Frequenz. Pro Zyklus wird eine 9er-Master-Crew-Komposition aktiviert:

| Tageszyklus | Lead-Crews | Unterstützer |
|---|---|---|
| Dawn Intake | `tradedesk_orchestrator`, `journal_audit_chain`, `observability_incident` | `cockpit_matrix`, `risk_portfolio_court`, `compliance_security_court` |
| Market Map | `market_cartography`, `technical_charting_quant`, `venue_capability` | `data_mesh_curator`, `regime_drift_watch` |
| Source Harvest | `source_intake`, `macro_geopolitical_map`, `onchain_topology` | `crypto_fundamental_research`, `forex_macro_research`, `elastic/spherion` retrieval |
| Thesis Forge | `crypto_fundamental_research`, `forex_macro_research`, `redteam_adversarial_review` | `personas`, `sentiment`, `causal_postmortem` |
| Quant Crucible | `akel_forecast_lab`, `strategy_backtest_arena`, `technical_charting_quant` | `risk_portfolio_court`, `data_mesh_curator` |
| Risk Court | `risk_portfolio_court`, `compliance_security_court`, `tradedesk_orchestrator` | `journal_audit_chain`, `venue_capability` |
| Execution Window | `execution_desk`, `bot_lifecycle`, `treasury_settlement` | `risk_portfolio_court`, `compliance_security_court`, `journal_audit_chain` |
| Audit Freeze | `journal_audit_chain`, `data_mesh_curator`, `knowledge_evolution` | `minio`, `postgres`, `elastic`, `spherion` |
| Causal Review | `causal_postmortem`, `regime_drift_watch`, `operator_training_simulation` | `redteam_adversarial_review`, `knowledge_evolution` |

---

## 5. Tool-Verteilung: nicht breit, sondern als Eigentumsmodell

Helges Vorlage hatte schon die richtige Richtung: Tool-Duplikate minimieren und state-changing Tools streng besitzen. MuM's verschärft das zu einem Eigentumsmodell.

### 5.1 Tool-Klassen

| Klasse | Beispiele | Darf mehrfach verteilt werden? | Owner-Prinzip |
|---|---|---|---|
| Read-only Market Data | `get_market_data`, `mt5_ohlcv`, `broker_positions` | Ja | Jede analysierende Crew darf lesen |
| Research Retrieval | `searxng_search`, `rsshub_entries`, `elasticsearch_search`, `spherion_search` | Ja | Research + Audit + Knowledge dürfen lesen |
| Forecast/ML | `akel_*forecast*`, `akel_*train*`, `akel_*drift*` | Eingeschränkt | `akel_forecast_lab_crew` besitzt, andere lesen Handoff |
| Backtest/Paper | `nodeeditor_*`, `papervenue_*`, `alphaarena_*` | Eingeschränkt | `strategy_backtest_arena_crew` besitzt |
| Execution | `*_order*`, `*_cancel*`, `hummingbot_start/stop`, `broker_order` | Nein | `execution_desk_crew` + Emergency only |
| Risk/Veto | `killswitch_*`, `risk_limits_*`, `portfolio_var` | Nein | `risk_portfolio_court_crew` |
| Compliance/Security | `credentials_check`, `token_security`, wallet verification | Nein | `compliance_security_court_crew` |
| Audit/Evidence Writes | `audit_log_append`, `postgresql_execute`, `minio_put_object`, `elasticsearch_index` | Sehr begrenzt | `journal_audit_chain` + `compliance_security_court` |
| Orchestration | `shizoai_kickoff`, `core_*`, `matrix_send`, `webhook_dispatch` | Begrenzt | `tradedesk_orchestrator` + `cockpit_matrix` |

### 5.2 Kein Research-Agent bekommt Execution-Tools

Das ist die wichtigste Linie:

- Research darf Thesen bauen.
- Charting darf Signal-Kandidaten bauen.
- Akel darf Forecasts bauen.
- Backtest darf Strategien validieren.
- Risk darf sizing/veto/kill-switch bewerten.
- Compliance darf Sicherheits-/Policy-Veto geben.
- **Nur ExecutionDesk darf aus einer genehmigten Entscheidung eine Route/Order machen.**

Wenn ein Research-Agent einen Trade vorschlägt, ist sein Output maximal:

```yaml
verdict: CANDIDATE
confidence: low|medium|high
evidence_links: [...]
required_next_crews:
  - technical_charting_quant_crew
  - risk_portfolio_court_crew
  - compliance_security_court_crew
not_allowed:
  - order_submit
  - bot_start
  - wallet_send
```

---

## 6. Agent-Raster: aus 53 Seeds zu 321 Home-Agents

Die vorhandenen 53 Megalodon-Agents bleiben nicht weg. Sie werden als **Seed-Agenten** in die neue Struktur übernommen und bekommen stabile IDs.

### ID-Schema

`MUMS-{sphere}-{crew}-{agent}`

Beispiele:

- `MUMS-3-01-001` — Market Cartography / Instrument Universe Mapper
- `MUMS-6-07-009` — Execution Desk / Slippage Route Builder
- `MUMS-9-01-013` — Journal Audit Chain / Cold Evidence Freezer

### Agent-Typen pro Crew

Jede 11- bis 13-Agenten-Crew besteht aus diesen Rollenfamilien:

| Rolle | Aufgabe | Typische Anzahl |
|---|---|---:|
| Commander | Crew-Leitung, Intake, Output-Envelope | 1 |
| Evidence Specialist | Quellen, Daten, Lineage | 1-2 |
| Domain Analyst | Fachlogik der Crew | 3-5 |
| Tool Operator | zuständiger Tool-Wrapper / MCP-Operator | 1-2 |
| Risk/Policy Liaison | Verbindung zu Risk/Compliance | 1 |
| Journal Witness | Audit-/Evidence-Ausgabe | 1 |
| Red-Team Mirror | Gegenargument / Failure Mode | 1 |
| Emergency Delegate | nur bei Risk/Incident aktiv | 0-1 |

### Beispiel: `execution_desk_crew` mit 12 Home-Agents

1. Execution Desk Commander
2. Venue Route Builder
3. Broker Order Adapter
4. MT5 Execution Adapter
5. Hummingbot Bot Operator
6. Slippage & Liquidity Estimator
7. Dry-Run Receipt Builder
8. Position Reconciliation Officer
9. Execution Policy Liaison
10. Kill-Switch Emergency Flattener
11. Audit Witness
12. Post-Trade Fill Analyzer

Cross-Aktivierungen:

- Agent 6 wird als Reviewer in `risk_portfolio_court_crew` aktiviert.
- Agent 8 wird als Witness in `journal_audit_chain_crew` aktiviert.
- Agent 10 wird nur im `emergency` Slot in `observability_incident_crew` aktiviert.

---

## 7. Knowledge Sheets: kein Textfriedhof, sondern Crew-Verträge

MuM's braucht Knowledge Sheets nicht als Lesestoff, sondern als **Verträge** zwischen Crews. Ein Knowledge Sheet darf nur dann existieren, wenn mindestens zwei Crews darauf referenzieren oder wenn es ein systemweites Gate definiert.

### 7.1 Pflicht-Knowledge aus Megalodon übernehmen

Diese bestehenden Knowledge-Dateien bleiben Kernbestand:

- `trading_policy_kb.md`
- `risk_limits_kill_switch_kb.md`
- `mcp_endpoint_inventory_kb.md`
- `akel_signal_handoff_contract_kb.md`
- `broker_venue_capabilities_kb.md`
- `mt5_symbol_timeframe_canon_kb.md`
- `persona_invocation_catalog_kb.md`
- `data_retention_audit_kb.md`
- `crisis_news_taxonomy_kb.md`

### 7.2 Neue MuM's-Knowledge-Sheets

| Sheet | Zweck | Primäre Crews |
|---|---|---|
| `mums_constitution_kb.md` | 3-6-9, slot rules, default-deny, owner model | alle |
| `agent_activation_slots_kb.md` | Home/Borrowed/Reviewer/Veto/Witness/Emergency Semantik | alle |
| `daily_9_cycle_schedule_kb.md` | 9 Tageszyklen, Trigger, Outputs, Cron/Kestra Hooks | Orchestrator, Observability, Journal |
| `tool_ownership_law_kb.md` | exakt welche Crew welche Tool-Klasse schreiben darf | alle |
| `execution_receipt_contract_kb.md` | dry-run/live receipt schema, no-silent-execution | Execution, Risk, Compliance, Journal |
| `research_evidence_contract_kb.md` | Quellenqualität, citations, confidence, counter-thesis | Research, RedTeam, Journal |
| `forecast_handoff_v2_kb.md` | Akel forecast darf niemals implizite Order sein | Akel, Backtest, Risk, Execution |
| `matrix_cockpit_protocol_kb.md` | Räume, Alerts, Human override, Incident-Kommunikation | Matrix, Observability, Orchestrator |
| `voice_operator_protocol_kb.md` | Voice command normalization, readback, confirmation | Voice, Matrix, Orchestrator |
| `spherion_trading_galaxy_schema_kb.md` | Bubble-Typen, Links, Evidence graph, semantic recall | Spherion, Knowledge, Journal |
| `terra_event_webhook_contract_kb.md` | Event schemas, webhook envelopes, retry/dead-letter | Terra, Orchestrator, Journal |
| `bot_lifecycle_policy_kb.md` | Hummingbot/AlphaArena Bot start/stop/degrade rules | BotLifecycle, Execution, Risk |
| `treasury_settlement_policy_kb.md` | Wallet, bridge, collateral, exchange transfers | Treasury, Compliance, Journal |
| `redteam_failure_modes_kb.md` | Manipulation, stale data, hallucinated tools, bad fills | RedTeam, Risk, Compliance |
| `incident_flattening_runbook_kb.md` | Kill-switch, flatten-only mode, restart-loop evidence | Observability, Risk, Execution |

### 7.3 Sheet-Format für den Importer

Für ShizoAI bleibt die bestehende Markdown-Konvention stabil:

```markdown
# Sheet Name KB

## Purpose
Kurz und operativ.

## Contract
Was müssen Crew-Outputs enthalten?

## Allowed Actions
Was darf eine Crew mit diesem Wissen tun?

## Forbidden Actions
Was darf sie ausdrücklich nicht tun?

## Handoff Schema
```yaml
field: value
```

## Referenced By
- crew_a
- crew_b
```

---

## 8. Importer-Strategie

Der bestehende Megalodon-Importer kann schon:

- `assets/crews/`
- `assets/crews-new/`
- `assets/knowledge/`
- `assets/knowledge-new/`
- `## Knowledge Sources` Parser
- Agent-Blocks mit `### Name` + ```yaml
- Tasks mit `### `task_id``

MuM's sollte daher nicht mit einem neuen Importformat starten. Erst Phase 1 bleibt **formatkompatibel**.

### 8.1 Dateistruktur

Vorschlag im bestehenden `assets/megalodon/`:

```text
assets/megalodon/
  docs/
    MUMS_MULTIPLE_UNIFIED_MASTERSWARM_CONCEPT.md
    MUMS_AGENT_ROSTER_PLAN.md
    MUMS_IMPORTER_HARDENING_PLAN.md
  crews-mums/
    3_market_cartography_crew.md
    ...
    9_operator_training_simulation_crew.md
  knowledge-mums/
    mums_constitution_kb.md
    ...
  audit-mums/
    validate_mums_crews.py
    MUMS_CREW_AUDIT_REPORT.md
    MUMS_TOOL_OWNERSHIP_MATRIX.csv
    MUMS_AGENT_ACTIVATION_MATRIX.csv
```

Dann in einer kontrollierten zweiten Phase entweder:

1. Importer um `crews-mums` / `knowledge-mums` erweitern, oder
2. gehärtete Dateien nach `crews-new` / `knowledge-new` spiegeln.

### 8.2 Validator-Hardening

Der jetzige Validator zählt Agents, Tasks, KBs und Tool-Duplikate. Für MuM's braucht er zusätzlich:

- Exakt 321 Home-Agents prüfen.
- Exakt 27 Crew-Dateien prüfen.
- Pro Sphäre exakt 107 Agents prüfen.
- Pro Agent maximal 3 Aktivierungs-Slots prüfen.
- State-changing Tool-Duplikate streng verbieten.
- Execution-/Risk-/Compliance-/Audit-Toolklassen gegen Owner-Matrix prüfen.
- Jede Crew muss mindestens 6 Default Tasks haben.
- Jede Crew muss `Process`, `Output Schema`, `Knowledge Sources` und `Forbidden Actions` haben.
- Jeder Agent braucht `id`, `home_crew`, `activation_slots`, `tool_policy`.

Empfohlenes Agent-YAML-Feld:

```yaml
id: MUMS-6-07-006
role: Slippage & Liquidity Estimator
goal: >
  Estimate slippage and liquidity impact for approved candidate orders.
home_crew: execution_desk_crew
activation_slots:
  - crew: risk_portfolio_court_crew
    mode: reviewer
  - crew: journal_audit_chain_crew
    mode: witness
tool_policy:
  class: execution_readiness
  writes_allowed: false
tools:
  - get_market_data
  - orderbook_snapshot
  - broker_positions
verbose: 2
memory: true
```

---

## 9. Output-Schemas: jeder Crew-Output ist maschinenlesbar

Alle Crews geben am Ende kein Prosa-Gefühl aus, sondern ein Envelope:

```yaml
mums_envelope_version: 1
crew: execution_desk_crew
cycle: execution_window
intent_id: ...
decision: PASS|REVISE|REJECT|ESCALATE|NO_TRADE
confidence: low|medium|high
evidence_links: []
risk_receipt: null
compliance_receipt: null
execution_receipt: null
journal_event_id: null
next_required_crews: []
forbidden_next_actions: []
```

Wichtig: Ein `PASS` aus Research ist kein Trade-PASS. Es ist nur ein Pass innerhalb seines Gates. Ein Trade braucht mindestens:

1. Research/Signal Candidate
2. Quant/Forecast/Backtest Evidence
3. Risk PASS
4. Compliance PASS
5. Execution Dry-run Receipt
6. Journal Event
7. optional Human Override bei live/high-risk

---

## 10. Matrix-Synapse als Cockpit

Matrix ist nicht nur Chat. Für MuM's ist Matrix das menschliche Cockpit:

| Room Type | Zweck |
|---|---|
| `#mums-desk` | globale Desk-Heartbeat, Kill-Switch, offene Tickets |
| `#mums-risk-court` | Risk PASS/REVISE/REJECT + Drawdown Alerts |
| `#mums-execution` | Dry-run receipts, fills, route proposals |
| `#mums-research` | Thesis outputs, source packs, counter-thesis |
| `#mums-incidents` | Pager, Grafana, flatten-only mode |
| `#mums-audit` | Journal head, evidence freeze, post-mortems |
| `#mums-voice` | transkribierte Voice-Kommandos + Readback |

Matrix-Bots dürfen niemals selbst Execution-Befehle erzeugen. Sie zeigen an, fragen nach Human Override, oder triggern ShizoAI-Kickoff mit klarer Intent-ID.

---

## 11. Spherion als Trading Galaxy

Spherion sollte das Langzeitgedächtnis für MuM's werden:

### Bubble-Typen

| Bubble Type | Beispiel |
|---|---|
| `asset` | BTC, EURUSD, XAUUSD |
| `venue` | Binance, Kraken, IBKR, MT5 Broker |
| `thesis` | BTC liquidity squeeze thesis |
| `signal` | Akel forecast event |
| `risk_event` | drawdown breach, correlation spike |
| `execution_receipt` | dry-run/live fill summary |
| `policy_clause` | max leverage, forbidden category |
| `incident` | bot degraded, feed outage |
| `postmortem` | causal review after veto |
| `knowledge_contract` | KB sheet reference |

### Links

- `supports`
- `contradicts`
- `caused_by`
- `blocked_by`
- `executed_as`
- `audited_by`
- `supersedes`
- `drifted_from`

Damit wird MuM's nicht nur eine Crew-Sammlung, sondern ein lernendes Knowledge-Geflecht.

---

## 12. Phasenplan

### Phase 0 — Preserve Megalodon

- Bestehende 11 Crews und 11 KBs unverändert lassen.
- Audit-Report als Baseline behalten.
- Keine Live-/Compose-/Container-Änderungen.

### Phase 1 — MuM's Concept + Roster

- Dieses Konzept ablegen.
- `MUMS_AGENT_ROSTER_PLAN.md` erzeugen.
- 27 Crew-Slugs und 321 Agent-IDs festschreiben.
- Bestehende 53 Megalodon-Agenten auf neue Home-Crews mappen.

### Phase 2 — Knowledge Contracts

- `knowledge-mums/` anlegen.
- 15 neue KBs schreiben.
- Bestehende 9 Kern-KBs referenzieren, nicht duplizieren.
- Cross-Crew-Verträge testen.

### Phase 3 — Crew Templates

- 27 Crew-Dateien in `crews-mums/` erzeugen.
- Pro Crew 11-13 Agents.
- Pro Crew mindestens 6 Tasks.
- Pro Agent Tool-Minimalität erzwingen.

### Phase 4 — Validator

- `validate_mums_crews.py` schreiben.
- Exakte Counts und Ownership-Regeln prüfen.
- CSV-Matrizen erzeugen:
  - Agent Activation Matrix
  - Tool Ownership Matrix
  - Crew Knowledge Matrix
  - State-Changing Tool Exceptions

### Phase 5 — Importer-Staging

- Entweder Importer um `crews-mums`/`knowledge-mums` erweitern,
- oder gehärtete Dateien nach `crews-new`/`knowledge-new` spiegeln.

### Phase 6 — Dry-run Cockpit

- Nur ShizoAI-Importer, keine Live-Trades.
- Matrix-Räume und Grafana-Dashboards als read-only Cockpit.
- 9 Tageszyklen als simulated tasks.

### Phase 7 — Paper-Only Autonomy

- PaperVenue, Hummingbot paper/sim, Tradeus dry-run.
- Risk/Compliance/Audit vollständig aktiv.
- Keine Live-Order ohne expliziten Human Override.

### Phase 8 — Controlled Live Windows

- Minimaler Asset-/Venue-Allowlist.
- Sehr kleine Size.
- Kill-Switch + flatten-only getestet.
- Jeder Live-Schritt mit Receipt und Journal.

### Phase 9 — Causal Evolution

- Postmortems in Spherion.
- Crew-Reweighting.
- Agent Deactivation bei schlechter Performance.
- Knowledge-Sheets aus realen Incidents härten.

---

## 13. Erste konkrete TODOs nach diesem Konzept

1. `MUMS_AGENT_ROSTER_PLAN.md` erstellen mit allen 27 Crews und 321 IDs.
2. Bestehende 53 Megalodon-Agents auf MuM's-Crews mappen.
3. `knowledge-mums/mums_constitution_kb.md` schreiben.
4. `knowledge-mums/tool_ownership_law_kb.md` schreiben.
5. `audit-mums/validate_mums_crews.py` entwerfen.
6. Eine Pilot-Crew vollständig schreiben: `6_execution_desk_crew.md` oder `6_tradedesk_orchestrator_crew.md`.
7. Validator gegen Pilot-Crew laufen lassen.
8. Dann erst alle 27 Crews generieren.

---

## 14. Kurzfassung für Helge

Megalodon bleibt der Hai. MuM's wird der Schwarm.

- Nicht ein Super-Agent.
- Nicht 321 Agents mit allen Tools.
- Sondern 321 sauber verankerte Rollen.
- 27 Super-Crews.
- 3 Sphären.
- 9 Zyklen.
- 6 Gates.
- 963 Aktivierungs-Slots.
- Execution bleibt eng.
- Risk und Compliance bleiben supreme veto.
- Journal ist append-only.
- Matrix ist Cockpit.
- Spherion ist Gedächtnis.
- Terra ist Event-/Knowledge-Pipeline.
- Akel denkt voraus, aber handelt nie direkt.
- Tradeus/Hummingbot/MT5 führen nur nach Gates aus.

Das Ziel ist kein lautes Agenten-Orchester, sondern ein resonanter Torus: jede Rolle weiß, wo sie sitzt, wann sie schwingt, wem sie widersprechen muss und wann sie schweigen muss.
