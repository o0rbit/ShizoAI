# MuM's Trading-MCP Stack Audit

Status: integrated into capability bundles and ownership matrix.  
Source inspected: `addons/auto/trading-mcp/`.

## Finding

The stack is not 7 but **8 trading-relevant MCP services** in one compose unit:

| Service | Port | Role | MuM's bundle |
|---|---:|---|---|
| `quantlib-mcp` | 8004 | QuantLib pricing/risk/calibration | `B02_quant_read` |
| `alphaarena-mcp` | 8007 | multi-agent paper competitions | `B04_backtest_paper` |
| `nodeeditor-mcp` | 8092 | visual MCP workflow/DAG backend | `B04_backtest_paper` |
| `papervenue-mcp` | 8007 | paper trading venue | `B04_backtest_paper` |
| `broker-mcp` | 8091 | generic broker interface | `B07_execution_live` |
| `geopolitical-mcp` | 8090 | GDELT/ReliefWeb/AIS macro intelligence | `B01_sentiment_read` |
| `personas-mcp` | 8006 | investment persona + Akel evidence bridge | `B03_akel_forecast` / `B11_swarm_admin` |
| `sentiment-mcp` | 8008 | sentiment feed/score/alerts | `B01_sentiment_read` |

## Exact tool surfaces found

### `quantlib-mcp`

Pattern: `ql_*` tools for term structures, exotic options, stochastic volatility, fixed income, DCF, calibration, VaR and portfolio optimization.

Examples found:

- `ql_discount_factor`
- `ql_forward_rate`
- `ql_build_yield_curve_from_deposits_swaps`
- `ql_asian_option_price`
- `ql_barrier_option_price`
- `ql_digital_option_price`
- `ql_heston_price_european`
- `ql_sabr_implied_vol`
- `ql_bond_price`
- `ql_dcf_compute`
- `ql_calibrate_heston`
- `ql_calibrate_sabr`
- `ql_var_historical`
- `ql_var_parametric`
- `ql_portfolio_optimize`
- `ql_sharpe_ratio`

### `alphaarena-mcp`

- `arena_list_competitions`
- `arena_create_competition`
- `arena_list_bots`
- `arena_register_bot`
- `arena_start_competition`
- `arena_get_leaderboard`

### `nodeeditor-mcp`

- `nodes_workflows`
- `nodes_get`
- `nodes_save`
- `nodes_replay`
- `nodes_delete`
- `nodes_runs`

### `papervenue-mcp`

- `list_markets`
- `place_order`
- `cancel_order`
- `get_positions`
- `get_pnl`
- `snapshot`

Important: these are paper venue tools with no `paper_*` prefix. Matrix rows were refactored to use the actual names.

### `broker-mcp`

- `broker_list`
- `broker_account`
- `broker_positions`
- `broker_order`
- `broker_cancel`

Important: `broker_order` and `broker_cancel` are real execution-class tools and belong only to `ExecutionDesk` with risk/compliance approval.

### `geopolitical-mcp`

- `geo_browse`
- `geo_events`
- `geo_maritime`

### `personas-mcp`

- `list_personas`
- `analyze`
- `compare`
- `activate_persona`
- `akel_list_signals`
- `akel_list_forecasts`
- `akel_record_feedback`

### `sentiment-mcp`

- `sentiment_score`
- `sentiment_feed`
- `sentiment_alerts`

Important: `sentiment_alerts(ack=true)` mutates alert state, so it is not broad research-safe even though read-only use is possible.

## Refactor decisions applied

- Trading-MCP exact services are now explicit in `MUMS_TOOL_OWNERSHIP_MATRIX.csv`.
- `papervenue-mcp` uses exact tool names instead of the wrong `paper_*` assumption.
- `broker-mcp` is split into safe reads vs live execution mutation.
- `sentiment-mcp` is split so alert ack state mutation is owner-gated.
- `personas-mcp.activate_persona` is admin/crew-mutation, not research-read.
- `geopolitical-mcp` is macro/sentiment read surface.
- Research-material expansion is acknowledged via `ResearchMaterialFactory`, Elastic/MinIO/Spherion and planned downloader-MCP.

## Research-material expansion

MuM's should not depend only on live feed snippets. It needs a corpus factory:

1. Discover URLs via RSSHub/SearXNG.
2. Bulk-download research artifacts to MinIO.
3. Extract text, tables, screenshots, image metadata and OCR.
4. Index chunks and metadata into Elasticsearch.
5. Link evidence into Spherion bubbles/galaxies.
6. Hand off curated bundles to research/risk crews.

No dedicated downloader addon was found in this pass. Treat `downloader-mcp` as planned unless an existing addon is later identified.

## Hard guardrail

Research crews may use read-only and analysis tools. They must never receive:

- `broker_order`
- `broker_cancel`
- live `place_*`, `execute_*`, `cancel_*`, `close_*`, `modify_*`, `switch_*`
- shell/admin tools
- destructive index/delete operations
