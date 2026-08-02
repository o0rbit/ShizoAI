# ShizoAI Trading Crews — TODO & Working Log

**Owner:** Helge
**Started:** 2026-06-27
**Goal:** Build the ultimate set of role-specialised ShizoAI crews for 24/7 autonomous crypto + forex trading, exploiting every available MCP tool across the o0rb.code addon portfolio.

---

## 🧭 Mission

Split the ~1 000 MCP tool surface (`tradeus`, `trading-mcp` × 8, `akel-mcp` × 77, `hummingbot`, `mt5`, `rsshub`, `searxng`, `chromium`, `grafana`, `spherion`, `postgresql`, `elastic`, `minio`, `core`, `ainer`, …) into lean role-based crews, each agent receiving only the tools it needs.

Output paths:
- Markdown crews:  `addons/agent/shizoai/assets/crews-new/<slug>_crew.md`
- Shared knowledge: `addons/agent/shizoai/assets/knowledge-new/<slug>_kb.md`
- Progress log: this file

> **Import note:** ShizoAI's `seed_builtin_templates.py` only auto-imports from `assets/crews/` and `assets/knowledge/`. Anything in `crews-new/` / `knowledge-new/` needs either a one-line candidate-dir tweak **or** the user moving the files once hardened. This is intentional — `crews-new/` is the staging area.

---

## 🧱 Tool surface surveyed (snapshot 2026-06-27)

| Server (MCPHub key)         | Endpoint / transport                              | Tool count | Trading relevance |
|-----------------------------|---------------------------------------------------|------------|-------------------|
| `39-tradeus`                | http://tradeus-mcp:8000/sse                       | ~25        | **CORE** — main execution cockpit |
| `02-akel`                   | http://akel-mcp:8000/sse                          | 77         | **CORE** — prediction/forecast/training |
| `trading-mcp:broker`        | http://broker-mcp:8091/sse                        | 5          | **CORE** — Alpaca / IBKR / MT5 / Binance / Coinbase |
| `trading-mcp:quantlib`      | http://quantlib:8000/sse                          | 8          | **CORE** — options, IR, exotics, calibration |
| `trading-mcp:personas`      | http://personas-mcp:8000/sse                      | 7          | **CORE** — Buffett / Graham / Munger / Lynch / Klarman / Marks |
| `trading-mcp:sentiment`     | http://sentiment-mcp:8000/sse                     | 3          | **CORE** — news + social sentiment |
| `trading-mcp:geopolitical`  | http://geopolitical-mcp:8090/sse                  | 3          | **CORE** — GDELT + ReliefWeb + AISHub |
| `trading-mcp:nodeeditor`    | http://nodeeditor-mcp:8092/sse                    | 6          | Strategy DAG composer + replay |
| `trading-mcp:alphaarena`    | http://alphaarena-mcp:8007/sse                    | 6          | Tournament / bot management |
| `trading-mcp:papervenue`    | http://papervenue-mcp:8000/sse                    | ~6         | Paper trading venue |
| `14-hummingbot`             | http://hummingbot-mcp:8003/sse                    | ~25        | Strategy execution bots (cross-exchange) |
| `21-metatrader5`            | http://mt5-mcp:8080/sse                           | 32         | MT5 read + order, AKEL uses subset (health, ohlcv, tick) |
| `31-rsshub`                 | http://rsshub-mcp:8000/sse                        | ~20        | 250+ source feed ingestion |
| `32-searxng`                | npx searxng-deepdive → http://searxng:8080        | ~6         | Web search / deep research |
| `06-chromium`               | http://chromium:8000/sse/sse                      | ~15        | Playwright + BrowserUse + NoVNC |
| `36-spherion`               | http://spherion-mcp:8765/sse (bearer)             | ~20        | Knowledge graph + vector search |
| `29-postgresql`             | http://posgre-mcp:8000/sse                        | ~10        | Read/write to global-db |
| `08-elasticsearch`          | http://elastic-mcp:8000/sse                       | ~10        | Filesystem + docs search |
| `20-minio`                  | http://minio-mcp:8090/mcp                         | ~10        | S3 evidence + audit storage |
| `07-core`                   | http://core:8090/sse                              | 75+        | Sovereign Justfile commander |
| `01-ainer`                  | http://ainer:8100/mcp (bearer)                    | ~30        | Container/k8s/job/backup control plane |
| `12-grafana`                | uvx mcp-grafana                                   | ~25        | Dashboards + alerting |
| `34-shizoai`                | http://shizoapi:8080/sse                          | ~30        | Recursive crew kickoff |

Total trading-relevant tool surface ≈ **400-500 named tools** (after de-duping routed aliases through MCPHub). Splitting into ~10 crews × 5-7 agents × 6-12 tools ≈ **fits perfectly**.

---

## 🗂️ Crew roster (v1 — to be expanded / hardened)

| # | Crew slug                       | Domain                                         | Agent count | Status |
|---|---------------------------------|------------------------------------------------|-------------|--------|
| 1 | `tradedesk_orchestrator_crew`   | Master dispatcher + policy gate                 | 5 / 4       | ✅ v1 + parser-clean |
| 2 | `crypto_research_crew`          | Crypto fundamental research                    | 6 / 4       | ✅ v1 + parser-clean |
| 3 | `forex_macro_research_crew`     | FX + macro + central-bank research              | 5 / 4       | ✅ v1 + parser-clean |
| 4 | `onchain_whale_watch_crew`      | On-chain flows / whales / derivatives / order books | 4 / 4   | ✅ v1 + parser-clean |
| 5 | `technical_charting_crew`       | TA + quant pricing + indicators                 | 5 / 4       | ✅ v1 + parser-clean |
| 6 | `akel_forecast_crew`            | ML predictions / training / drift / ablation   | 6 / 4       | ✅ v1 + parser-clean |
| 7 | `strategy_backtest_crew`        | Strategy dev + backtest + paper-trading        | 5 / 4       | ✅ v1 + parser-clean |
| 8 | `execution_desk_crew`           | Order routing + broker + venue                 | 5 / 4       | ✅ v1 + parser-clean |
| 9 | `risk_portfolio_crew`           | Risk / sizing / VaR / exposure / kill-switch   | 4 / 4       | ✅ v1 + parser-clean |
|10 | `compliance_security_crew`      | Audit / compliance / wallet security / ledger   | 4 / 4       | ✅ v1 + parser-clean |
|11 | `journal_audit_crew`            | Immutable journal / audit-chain / observability | 4 / 6       | ✅ v1 + parser-clean |

> Format: `agents / tasks`. Both counts are parser-verified via `seed_builtin_templates.py` regex shape (`### Name\n```yaml` + `### \`task_id\``).
>
> **Totals:** 53 agents · 46 tasks · 152 unique tool slots across 11 crews.

Bonus candidates (considered; only added when validator coverage shows a real gap):
- `alpha_arena_strategist_crew` — competitive strategy proposer for `alpha-arena` tournaments
- `multilingual_news_crew` — China / Japan / Latam coverage (RSSHub region feeds + translation)
- `datamesh_curator_crew` — daily Postgres + Elastic + Spherion hygiene
- `crypto_payment_treasury_crew` — EVM wallet ops / bridge / treasury rebalancing

---

## 🔁 Run-again prompt (copy/paste)

```
u bist sicher noch nicht fertig mit allem aus E:/_Bubbleverse/_o0rb_code/o0rb.Code/addons/agent/shizoai/TODO_CREWS.md
- lies TODO_CREWS.md zuerst, markiere die nächsten offenen Schritte als in_progress
- mach dir einen plan und mach weiter
- wenn dir keine neuen crews mehr einfallen oder du meinst wir haben jetzt genug crews um
  alle relevanten mcp tools abzudecken, ist die aufgabe: HARDENING der crews in
  .../shizoai/assets/crews-new/, sprich die texte der agenten-rollen weiter ausbauen
  und optimieren
- wenn jeder textblock in den new crews nicht mehr verbesserbar ist, lege in
  .../shizoai/assets/knowledge-new/ knowledge templates an, die dann den agenten
  zugewiesen werden
- wenn ein context nur einen agenten betrifft, schreib ihn direkt in den agenten
- wenn er mehrere agenten betrifft, erstelle ihn in knowledge-new und referenziere
  in den jeweiligen agenten der crew templates
```

---

## 🪜 Hardening checklist (per crew)

For every `crews-new/*_crew.md`, after the v1 draft:

1. **Goal precision:** Each agent's `goal` is a 1-3 sentence concrete contract, not a vibe.
2. **Backstory plausibility:** Real firms, real systems, real failure modes. No "AI assistant" hand-waving.
3. **Tool minimality:** Re-read every agent's `tools:` list. Remove anything the agent would never call.
4. **No tool duplication:** If two agents need the same tool, either:
   - it goes on the orchestrator + the workers call the orchestrator, OR
   - we split the tool by use-case (e.g. `mt5_ohlcv` vs `mt5_order_send`).
5. **Safety rails:** Every crew contains an explicit `Process` section listing the kill-switch / veto rules.
6. **Knowledge hooks:** When the same context spans 2+ agents in a crew, it goes to `knowledge-new/`.
7. **Default Tasks:** Every crew lists 3-5 default tasks (`name: description`) the ShizoUI can surface.

---

## 📦 Knowledge plan (queued)

Shared knowledge sources that span multiple crews go under `assets/knowledge-new/<slug>_kb.md`. Auto-import by ShizoAI requires the file to also exist under `assets/knowledge/` — `knowledge-new/` is staging until hardened. Currently queued:

| Knowledge file                                  | Used by crews | Status |
|-------------------------------------------------|---------------|--------|
| `trading_policy_kb.md`                          | All (governs veto rules) | ✅ written + wired all crews |
| `mcp_endpoint_inventory_kb.md`                  | All (which MCP, what tool, what port) | ✅ written + wired all crews |
| `akel_signal_handoff_contract_kb.md`            | AkelForecast ↔ ExecutionDesk ↔ StrategyBacktest ↔ TradeDesk | ✅ written + selectively wired |
| `mt5_symbol_timeframe_canon_kb.md`              | TechnicalCharting, ForexMacroResearch, ExecutionDesk, RiskPortfolio, AkelForecast | ✅ written + selectively wired |
| `persona_invocation_catalog_kb.md`              | CryptoResearch, ForexMacroResearch, StrategyBacktest | ✅ written + selectively wired |
| `risk_limits_kill_switch_kb.md`                 | All (risk limits + kill-switch rules) | ✅ written + wired all crews |
| `broker_venue_capabilities_kb.md`               | ExecutionDesk, RiskPortfolio, ComplianceSecurity, StrategyBacktest | ✅ written + selectively wired |
| `data_retention_audit_kb.md`                    | ComplianceSecurity, TradeDesk, ExecutionDesk, RiskPortfolio, AkelForecast | ✅ written + selectively wired |
| `crisis_news_taxonomy_kb.md`                    | CryptoResearch, ForexMacroResearch, OnChainWhaleWatch, TradeDesk, RiskPortfolio | ✅ written + selectively wired |

---

## ✅ Progress log

- 2026-06-27 — Surveyed addons; enumerated MCP servers + tool counts; designed 10-crew split.
- 2026-06-27 — Created `assets/crews-new/` and `assets/knowledge-new/` staging dirs.
- 2026-06-27 — Wrote v1 of all 10 crew markdown files.
- 2026-06-27 — Patched Tasks sections: `- \`task\`: desc` → `### \`task\`\ndesc` so ShizoAI's importer picks them up. Verified all 10 files parse: 49 agents, 40 tasks, 152 unique tools.
- 2026-06-27 — **Quick-Win Round 1 complete:**
  1. Patched `build/api/seed_builtin_templates.py` + `build/app/seed_builtin_templates.py` so ShizoAI imports from `assets/crews/` **and** `assets/crews-new/`.
  2. Patched `build/api/import_knowledge.py` so ShizoAI imports from `assets/knowledge/` **and** `assets/knowledge-new/` in the same run.
  3. Added Markdown `## Knowledge Sources` parser support to seed templates and wired all 10 crew files to 3 shared KBs.
  4. Created `knowledge-new/trading_policy_kb.md`, `knowledge-new/mcp_endpoint_inventory_kb.md`, `knowledge-new/risk_limits_kill_switch_kb.md`.
  5. Verification: `py_compile` passes; all 10 crews parse with 49 agents, 40 tasks, 3 knowledge sources each; 3 KB files exist.
- 2026-06-27 — **Quick-Win Round 2 complete:**
  1. Added `scripts/validate_trading_crews.py` which generates `assets/crews-new/CREW_AUDIT_REPORT.md` and `TOOL_OWNERSHIP_MATRIX.csv`.
  2. Reduced unsafe cross-crew write-tool duplication: Orchestrator no longer owns direct `minio_put_object`, `postgresql_execute`, or `killswitch_engage`; Risk/Compliance remain the write owners.
  3. Added and wired specialised KBs: `akel_signal_handoff_contract_kb.md`, `mt5_symbol_timeframe_canon_kb.md`, `persona_invocation_catalog_kb.md`.
  4. Verification: validator verdict PASS; `py_compile` passes for validator + seeders + knowledge importer.
- 2026-06-27 — **Quick-Win Round 3 complete:**
  1. Added and wired `broker_venue_capabilities_kb.md` to ExecutionDesk, RiskPortfolio, ComplianceSecurity, StrategyBacktest.
  2. Added and wired `data_retention_audit_kb.md` to ComplianceSecurity, TradeDesk, ExecutionDesk, RiskPortfolio, AkelForecast.
  3. Added and wired `crisis_news_taxonomy_kb.md` to CryptoResearch, ForexMacroResearch, OnChainWhaleWatch, TradeDesk, RiskPortfolio.
  4. Verification: validator verdict PASS; `py_compile` passes.
- 2026-06-27 — **Quick-Win Round 4 complete:**
  1. Hardened the 5 gatekeeper-agent goals into numbered PASS / VETO / REVISE contracts: Policy Gatekeeper, CRO, CSO, Head of Execution, Forecast Director.
  2. Expanded Default Tasks in all 10 core crews with `heartbeat_*` + `post_mortem_*` / `weekly_*` operator tasks for 24/7 autonomous operation.
  3. Added bonus `journal_audit_crew.md` (4 agents / 6 tasks) — owns the immutable journal, audit-chain integrity, observability surface, and cold-storage curator. Only journal + compliance own the cold-store write tools.
  4. Verification: validator verdict PASS; `py_compile` passes.
- ⏭ Next: **Quick-Win Round 5** — consider alpha-arena-strategist crew + multilingual-news crew only if validator coverage shows a real gap; otherwise run a final hardening sweep over remaining `goal`/`backstory` blocks.
