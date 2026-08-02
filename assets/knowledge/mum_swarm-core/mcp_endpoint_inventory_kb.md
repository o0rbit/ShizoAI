# mcp_endpoint_inventory_kb

> Auto-generated 2026-07-17 from MUMS_TOOL_OWNERSHIP_MATRIX.csv (SSOT).
> Source-of-truth: `assets/MuM's/docs/MUMS_TOOL_OWNERSHIP_MATRIX.csv`
> Side-effect-classes: R0_read_only, R1_analysis_compute, R2_persistent_state, R3_external_world, R4_money_movement

## Bundle → Endpoint Inventory

### B00_market_read
- Tool count: 20
- Tools:
  - `elasticsearch.search_*|query_*|get_*|list_* [R0_read_only]`
  - `grafana.query_*|list_*|get_*|search_*|check_datasources_health|generate_deeplink [R0_read_only]`
  - `rsshub.(.*_)?(create_|delete_|update_|refresh_|save_|mark_|toggle_|add_|remove_|activate_|deactivate_|import_) [R3_state_write]`
  - `rsshub.(.*_)?(list_|get_|read_|search_|fetch_|discover|export|fetch_counters|healthcheck|fetch_original_content|get_icon|get_enclosure|flush_history|profile_switch|wipe_active_feeds) [R0_read_only]`
  - `searxng.search*|web_url_read [R0_read_only]`
  - `tradeus.analyze_orderbook_imbalance [R1_analysis_compute]`
  - `tradeus.check_system_status [R0_read_only]`
  - `tradeus.get_current_price [R0_read_only]`
  - `tradeus.get_full_market_setup [R0_read_only|R1_analysis_compute]`
  - `tradeus.get_historical_candles [R0_read_only]`
  - `tradeus.get_stored_data_summary [R0_read_only]`
  - `tradeus.market_data [R0_read_only|R1_analysis_compute]`
  - `tradeus.marketdata_get_candles [R0_read_only]`
  - `tradeus.marketdata_get_orderbook [R0_read_only]`
  - `tradeus.marketdata_get_price [R0_read_only]`
  - `tradeus.marketdata_get_sources_status [R0_read_only]`
  - `tradeus.marketdata_get_tickers [R0_read_only]`
  - `tradeus.marketdata_get_top_movers [R0_read_only]`
  - `tradeus.marketdata_list_markets [R0_read_only]`
  - `tradeus.marketdata_list_supported_sources [R0_read_only]`

### B01_sentiment_read
- Tool count: 17
- Tools:
  - `geopolitical-mcp.geo_browse [R0_read_only]`
  - `geopolitical-mcp.geo_events [R0_read_only|R1_analysis_compute]`
  - `geopolitical-mcp.geo_maritime [R0_read_only]`
  - `sentiment-mcp.sentiment_alerts [R0_read_only|R2_append_only]`
  - `sentiment-mcp.sentiment_feed [R0_read_only]`
  - `sentiment-mcp.sentiment_score [R1_analysis_compute]`
  - `tradeus.analyze_combined_sentiment [R0_read_only|R1_analysis_compute]`
  - `tradeus.analyze_google_trends [R0_read_only|R1_analysis_compute]`
  - `tradeus.analyze_news_sentiment [R0_read_only|R1_analysis_compute]`
  - `tradeus.analyze_reddit_sentiment [R0_read_only|R1_analysis_compute]`
  - `tradeus.analyze_twitter_sentiment [R0_read_only|R1_analysis_compute]`
  - `tradeus.analyze_whale_movements [R0_read_only|R1_analysis_compute]`
  - `tradeus.check_fear_and_greed [R0_read_only|R1_analysis_compute]`
  - `tradeus.check_retail_sentiment [R0_read_only|R1_analysis_compute]`
  - `tradeus.compare_tokens [R0_read_only|R1_analysis_compute]`
  - `tradeus.get_alpha_score [R0_read_only|R1_analysis_compute]`
  - `tradeus.scan_pending_whales [R0_read_only|R1_analysis_compute]`

### B02_quant_read
- Tool count: 56
- Tools:
  - `quantlib-mcp.ql_* [R1_analysis_compute]`
  - `quantlib.ql_*|calculate_*|price_*|build_*|get_* [R1_analysis_compute]`
  - `tradeus.analysis [R1_analysis_compute]`
  - `tradeus.analyze_covered_call [R1_analysis_compute]`
  - `tradeus.analyze_dynamic_trend [R1_analysis_compute]`
  - `tradeus.analyze_funding_opportunity [R1_analysis_compute]`
  - `tradeus.calculate_dynamic_stop_loss [R1_analysis_compute]`
  - `tradeus.calculate_funding_apy [R1_analysis_compute]`
  - `tradeus.calculate_funding_position [R1_analysis_compute]`
  - `tradeus.calculate_greens [R1_analysis_compute]`
  - `tradeus.calculate_impermanent_loss [R1_analysis_compute]`
  - `tradeus.calculate_optimal_position_size [R1_analysis_compute]`
  - `tradeus.calculate_portfolio_var [R1_analysis_compute]`
  - `tradeus.calculate_stat_arb [R1_analysis_compute]`
  - `tradeus.calculate_wallet_risk [R1_analysis_compute]`
  - `tradeus.check_contract_mempool_traffic [R1_analysis_compute]`
  - `tradeus.check_mtf_alignment [R1_analysis_compute]`
  - `tradeus.compare_exchanges [R1_analysis_compute]`
  - `tradeus.detect_market_regime [R1_analysis_compute]`
  - `tradeus.estimate_bridge_time_and_fees [R1_analysis_compute]`
  - `tradeus.estimate_yield_farming_returns [R1_analysis_compute]`
  - `tradeus.find_bridge_arbitrage [R1_analysis_compute]`
  - `tradeus.find_funding_arbitrage [R1_analysis_compute]`
  - `tradeus.get_all_crosschain_opportunities [R1_analysis_compute]`
  - `tradeus.get_correlation_heatmap [R1_analysis_compute]`
  - `tradeus.get_crosschain_prices [R1_analysis_compute]`
  - `tradeus.get_current_regime_confidence [R1_analysis_compute]`
  - `tradeus.get_funding_opportunities [R1_analysis_compute]`
  - `tradeus.get_funding_schedule [R1_analysis_compute]`
  - `tradeus.get_gas_price_estimate [R1_analysis_compute]`
  - `tradeus.get_onchain_balance [R1_analysis_compute]`
  - `tradeus.get_options_chain [R1_analysis_compute]`
  - `tradeus.get_pool_composition [R1_analysis_compute]`
  - `tradeus.get_token_balance [R1_analysis_compute]`
  - `tradeus.get_top_historical_strategies [R1_analysis_compute]`
  - `tradeus.get_transaction_history [R1_analysis_compute]`
  - `tradeus.get_wallet_balance [R1_analysis_compute]`
  - `tradeus.get_wallet_portfolio [R1_analysis_compute]`
  - `tradeus.hummingbot_get_price [R1_analysis_compute]`
  - `tradeus.hummingbot_list_accounts [R1_analysis_compute]`
  - `tradeus.hummingbot_list_portfolio [R1_analysis_compute]`
  - `tradeus.list_available_regimes [R1_analysis_compute]`
  - `tradeus.list_wiki_topics [R1_analysis_compute]`
  - `tradeus.options [R1_analysis_compute]`
  - `tradeus.price_option_black_scholes [R1_analysis_compute]`
  - `tradeus.read_knowledge_wiki [R1_analysis_compute]`
  - `tradeus.regime [R1_analysis_compute]`
  - `tradeus.scan_for_flash_crash [R1_analysis_compute]`
  - `tradeus.scan_for_sandwich_attacks [R1_analysis_compute]`
  - `tradeus.simulate_transaction_outcome [R1_analysis_compute]`
  - `tradeus.simulate_wallet_trade [R1_analysis_compute]`
  - `tradeus.suggest_options_strategy [R1_analysis_compute]`
  - `tradeus.track_whale_wallet [R1_analysis_compute]`
  - `tradeus.validate_position_limit [R1_analysis_compute]`
  - `tradeus.validate_trade_risk [R1_analysis_compute]`
  - `tradeus.yield_farming [R1_analysis_compute]`

### B03_akel_forecast
- Tool count: 8
- Tools:
  - `akel.(.*_)?(create_|set_|train_|transition_|dispatch_|register_|upsert_|build_|publish_|force_|evaluate_|forge_|promote_|apply_|resolve_|ingest_|mutate_|admin_|backfill|admin_file_|agentic|admin_files_) [R3_state_write]`
  - `akel.(.*_)?(list_|get_|query_|read_|forecast_|signal_|predict_|fetch_|search_|snapshot_|view_|show_|export_|candles_|health_|price_|orderbook_|ohlc_|ticker_|sources_|snapshots_|status_|health_check|active_sources|analyze_|backtest_|binance_backfill|build_evidence_features|calibration_|compare_|create_cross_market_ensemble|create_dataset_manifest|create_feature_set|create_promotion_proposal|create_rsshub_campaign|dispatch_|federation_|get_agentic_model|get_forecast_lineage|get_ingest_status|get_market_bars|get_source|get_symbolic_matrix|ingest_|lichen_|marketdata_|mt5_|options_) [R0_read_only|R1_analysis_compute]`
  - `personas-mcp.akel_list_signals|akel_list_forecasts [R0_read_only|R1_analysis_compute]`
  - `personas-mcp.akel_record_feedback [R2_append_only]`
  - `personas-mcp.analyze [R1_analysis_compute]`
  - `personas-mcp.compare [R1_analysis_compute]`
  - `personas-mcp.list_personas [R0_read_only]`
  - `terra.(.*_)?(mesh_predict|get_predictions|get_metrics|compare_with_baseline|predict|get_signal|active_sources|adversarial_score|arena_leaderboard|arena_predictions|arena_strategies|get_arena|backtest_equity_curve|backtest_runs|backtest_trades|explainer_get|explainer_list|check_drift|discover_causal_dag|get_causal|motte_catalog|motte_bricks_list|motte_aqp_validate|motte_admin_files_list|motte_boot_frame|forge_list) [R0_read_only|R1_analysis_compute]`

### B04_backtest_paper
- Tool count: 11
- Tools:
  - `alphaarena-mcp.arena_create_competition|arena_register_bot|arena_start_competition [R3_state_write]`
  - `alphaarena-mcp.arena_list_competitions|arena_list_bots|arena_get_leaderboard [R0_read_only]`
  - `nodeeditor-mcp.nodes_save|nodes_replay|nodes_delete [R3_state_write]`
  - `nodeeditor-mcp.nodes_workflows|nodes_get|nodes_runs [R0_read_only]`
  - `papervenue-mcp.list_markets|snapshot|get_positions|get_pnl [R0_read_only|R1_analysis_compute]`
  - `papervenue-mcp.place_order|cancel_order [R3_state_write]`
  - `terra.(.*_)?(run_backtest|backtest_run|backtest_runs|backtest_trades|validate_*|compare_*|list_*|get_*|evaluate_promotion|forge_promote|force_promote|motte_apply_command|motte_brick_resolve|explainer_predict|arena_run_tick|arena_register_strategy|ingest_news) [R1_analysis_compute]`
  - `tradeus.backtest_options_strategy [R1_analysis_compute|R3_state_write]`
  - `tradeus.ingest_historical_data [R1_analysis_compute|R3_state_write]`
  - `tradeus.optimize_strategy_parameters [R1_analysis_compute|R3_state_write]`
  - `tradeus.run_strategy_backtest [R1_analysis_compute|R3_state_write]`

### B05_memory_read
- Tool count: 3
- Tools:
  - `minio.get_*|list_*|stat_*|read_* [R0_read_only]`
  - `postgresql.select_*|query_readonly|list_*|describe_* [R0_read_only]`
  - `spherion.galaxy_list|galaxy_get|galaxy_get_verse|galaxy_stats|bubble_get|bubble_list|bubble_list_by_type|link_get|memory_recent|memory_search|search*|get_connected_bubbles|get_bubbles_in_radius|get_orbit_position|stats|services_status [R0_read_only]`

### B06_memory_write
- Tool count: 7
- Tools:
  - `downloader-planned.download_*|mirror_*|crawl_*|archive_* [R2_append_only|R3_state_write]`
  - `elasticsearch.index_*|bulk_*|ingest_* [R3_state_write]`
  - `minio.put_*|upload_*|copy_*|minio_put_object [R2_append_only|R3_state_write]`
  - `postgresql.insert_audit_*|insert_journal_*|upsert_evidence_*|postgresql_execute [R2_append_only|R3_state_write]`
  - `spherion.memory_store|bubble_create|bubble_update|bubble_link|link_create|galaxy_create_snapshot [R2_append_only|R3_state_write]`
  - `tradeus.whale_alert [R2_append_only]`
  - `tradeus.write_knowledge_wiki [R2_append_only]`

### B07_execution_live
- Tool count: 35
- Tools:
  - `broker-mcp.broker_list|broker_account|broker_positions [R0_read_only]`
  - `broker-mcp.broker_order|broker_cancel [R4_execution_market]`
  - `hummingbot.hummingbot_start_bot|hummingbot_stop_bot|hummingbot_cancel_order|hummingbot_place_order|start_*|stop_*|cancel_*|execute_* [R4_execution_market]`
  - `hummingbot.hummingbot_status|hummingbot_market_snapshot|hummingbot_get_price|hummingbot_active_bots|hummingbot_list_portfolio|hummingbot_portfolio_value_usd|hummingbot_trade_history [R0_read_only]`
  - `mqtt_bridge.mqtt_health|mqtt_recent_events|mqtt_tail [R0_read_only]`
  - `mqtt_bridge.mqtt_publish [R5_admin_shell_or_system]`
  - `tradeus.calculate_best_execution_route [R0_read_only]`
  - `tradeus.cancel_execution_order [R4_execution_market]`
  - `tradeus.close_tradfi_position [R4_execution_market]`
  - `tradeus.execute_cross_exchange_arbitrage [R4_execution_market]`
  - `tradeus.execute_crosschain_swap [R4_execution_market]`
  - `tradeus.execute_dex_web3_swap [R4_execution_market]`
  - `tradeus.execute_funding_arbitrage [R4_execution_market]`
  - `tradeus.execute_tradfi_order [R4_execution_market]`
  - `tradeus.execute_twap_order [R4_execution_market]`
  - `tradeus.execute_twap_strategy [R4_execution_market]`
  - `tradeus.execute_vwap_order [R4_execution_market]`
  - `tradeus.get_execution_quality_report [R0_read_only]`
  - `tradeus.get_tradfi_account_state [R0_read_only]`
  - `tradeus.get_tradfi_candles [R0_read_only]`
  - `tradeus.get_tradfi_positions [R0_read_only]`
  - `tradeus.hummingbot_active_bots [R2_persistent_state]`
  - `tradeus.hummingbot_market_snapshot [R2_persistent_state]`
  - `tradeus.hummingbot_portfolio_value_usd [R2_persistent_state]`
  - `tradeus.hummingbot_status [R2_persistent_state]`
  - `tradeus.hummingbot_trade_history [R2_persistent_state]`
  - `tradeus.list_active_execution_orders [R0_read_only]`
  - `tradeus.list_tradfi_symbols [R0_read_only]`
  - `tradeus.modify_tradfi_position [R4_execution_market]`
  - `tradeus.mqtt_health [R2_persistent_state]`
  - `tradeus.mqtt_publish [R2_persistent_state]`
  - `tradeus.mqtt_recent_events [R2_persistent_state]`
  - `tradeus.mqtt_tail [R2_persistent_state]`
  - `tradeus.place_smart_order [R4_execution_market]`
  - `tradeus.switch_tradfi_account [R4_execution_market]`

### B08_risk_veto
- Tool count: 6
- Tools:
  - `grafana.create_annotation|update_annotation [R2_append_only|R3_state_write]`
  - `tradeus.check_circuit_status [R0_read_only]`
  - `tradeus.initialize_circuit_breaker|manual_circuit_reset|record_trade_pnl [R2_append_only|R3_state_write]`
  - `tradeus.record_trade_pnl|initialize_circuit_breaker|manual_circuit_reset [R2_append_only|R3_state_write]`
  - `tradeus.risk [R1_analysis_compute|R2_append_only|R3_state_write]`
  - `wallet_manager.get_wallet_balance|get_wallet_portfolio|get_token_balance|get_transaction_history|calculate_wallet_risk [R0_read_only|R1_analysis_compute]`

### B09_compliance_security
- Tool count: 7
- Tools:
  - `grafana.create_incident|alerting_manage_rules|install_plugin [R5_admin_shell_or_system]`
  - `security.credentials_check|permissions_list|token_security|shield_contract_check|mev_protect_check [R0_read_only|R1_analysis_compute]`
  - `tradeus.route_via_private_mempool [R5_admin_shell_or_system]`
  - `tradeus.scan_for_sandwich_attacks|get_gas_price_estimate|simulate_transaction_outcome|check_contract_mempool_traffic [R0_read_only|R1_analysis_compute]`
  - `tradeus.scan_highest_yield_pools [R1_analysis_compute]`
  - `tradeus.scan_protocol_tvl [R1_analysis_compute]`
  - `tradeus.scan_yield_opportunities [R1_analysis_compute]`

### B10_cockpit_comm
- Tool count: 4
- Tools:
  - `matrix-synapse.get_*|list_*|identify_active_users [R0_read_only]`
  - `matrix-synapse.send_message|send_direct_message|create_room|invite_user|join_room|leave_room|set_room_name|set_room_topic [R2_append_only|R3_state_write]`
  - `voicebox.transcribe_*|synthesize_*|speak_*|status_* [R0_read_only|R2_append_only]`
  - `webhook.webhook_send_alert|webhooks_dispatch|webhook_deliveries_list [R2_append_only|R3_state_write]`

### B11_swarm_admin
- Tool count: 9
- Tools:
  - `dify|mcphub.create_*|update_*|delete_*|install_*|configure_* [R5_admin_shell_or_system]`
  - `dify|mcphub.list_*|get_*|status_*|health_* [R0_read_only]`
  - `hermes-agent.agent_chat|agent_set_primary_model [R3_state_write]`
  - `hermes-agent.agent_shell|hermes_execute [R5_admin_shell_or_system]`
  - `hermes-agent.agent_status|gateway_health|agent_list_models|agent_list_sessions|agent_get_session [R0_read_only]`
  - `personas-mcp.activate_persona [R3_state_write]`
  - `shizoai.create_*|update_*|delete_*|import_*|seed_*|activate_* [R3_state_write|R5_admin_shell_or_system]`
  - `shizoai.list_*|get_*|search_*|validate_*|preview_*|shizoai_kickoff [R0_read_only|R3_state_write]`
  - `spherion.bubble_delete|galaxy_delete [R5_admin_shell_or_system]`

### DENY
- Tool count: 11
- Tools:
  - `GLOBAL_DENY_FOR_RESEARCH.agent_shell [R4_execution_market|R5_admin_shell_or_system]`
  - `GLOBAL_DENY_FOR_RESEARCH.broker_cancel [R4_execution_market|R5_admin_shell_or_system]`
  - `GLOBAL_DENY_FOR_RESEARCH.broker_order [R4_execution_market|R5_admin_shell_or_system]`
  - `GLOBAL_DENY_FOR_RESEARCH.cancel_* [R4_execution_market|R5_admin_shell_or_system]`
  - `GLOBAL_DENY_FOR_RESEARCH.close_* [R4_execution_market|R5_admin_shell_or_system]`
  - `GLOBAL_DENY_FOR_RESEARCH.execute_* [R4_execution_market|R5_admin_shell_or_system]`
  - `GLOBAL_DENY_FOR_RESEARCH.hermes_execute [R4_execution_market|R5_admin_shell_or_system]`
  - `GLOBAL_DENY_FOR_RESEARCH.modify_* [R4_execution_market|R5_admin_shell_or_system]`
  - `GLOBAL_DENY_FOR_RESEARCH.mqtt_publish [R4_execution_market|R5_admin_shell_or_system]`
  - `GLOBAL_DENY_FOR_RESEARCH.place_* [R4_execution_market|R5_admin_shell_or_system]`
  - `GLOBAL_DENY_FOR_RESEARCH.switch_* [R4_execution_market|R5_admin_shell_or_system]`

## AKEL TOOL_DEFS Parity Confirmed — 166/166 (2026-07-20, MUMS-11.6)

Workspace-canonical count: **166 akel TOOL_DEFS** in `/workspace/user0/o0rb.code/addons/use/akel/build/src/akel_mcp/server.py`.
Deployed image `o0rb/akel-mcp:v6.61` count: **166 TOOL_DEFS** ✅ (parity — no drift).

**Verified 2026-07-20** (docker exec into live container):
```bash
docker exec o0rb-akel-mcp python3 -c "from akel_mcp.server import TOOL_DEFS; print(len(TOOL_DEFS))"
# Output: 166
```

Earlier speculation about v6.31 having 139 was based on outdated info. Image v6.61 already contains the full TOOL_DEFS.

### Category distribution (166 total)

| Pattern | Count | Status |
|---------|-------|--------|
| `akel_*` (forecast + analysis) | 137 | workspace + container |
| `akel_marketdata_*` (prices) | 8 | workspace + container |
| Unprefixed helpers (run_bot, stop_bot, add_provider, ...) | 14 | workspace + container |
| `akel_lichen_*` (model) | 5 | workspace + container |
| `akel_mt5_*` (forex) | 2 | workspace + container |
| **Total** | **166** | ✅ parity |

### Verification artifacts

- `addons/agent/shizoai-react/build/api/tests/test_phase_28_akel_tool_defs.py` — 26/26 tests pass
- Workspace: 166 (parsed via line-range regex)
- Container: 166 (docker exec confirmation)

## Bundle Resolution Rules

1. Read-only bundles (B00, B02, B05) — no approval needed, `duplicate_policy=shared_safe_read`
2. Persistent-state bundles (B06, B07, B09, B10, B11) — require `owner_only` or `append_only` approval chain
3. Money-movement (B07 execution) — requires `risk_owner_policy` approval + circuit breaker check
4. Risk veto (B08) — veto_only write_policy; can halt any B07 execution

## Cross-References

- `bundle_tool_resolution_kb.md` — Bundle → Tool mapping
- `owner_veto_chain_kb.md` — Owner approval chains per bundle
- `risk_limits_kill_switch_kb.md` — Risk veto + circuit breaker policy
