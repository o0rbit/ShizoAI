# OnchainFlowCrew (MuM's)

> Crew ID: `MUMS-C-F-10`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B00_market_read, B01_sentiment_read, B02_quant_read`
> Agent count: 9
> KBs: `numerology_mums_kb`, `onchain_flow_kb`, `whale_wallet_history_kb`
> Re-distributed from: `F-04 CryptoResearch + M-03 MEVSecurity`

---

### `WhaleWalletWatcher`

**Agent ID:** `MUMS-A-M-04-04`
**Role:** `gatekeeper`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `onchain_flow_kb`
- `whale_wallet_history_kb`

**Default tasks:**

### `whalewalletwatcher_periodic`
WhaleWalletWatcher periodic task for OnchainFlowCrew

---

### `CrosschainBridgeScout`

**Agent ID:** `MUMS-A-M-04-05`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `onchain_flow_kb`
- `whale_wallet_history_kb`

**Default tasks:**

### `crosschainbridgescout_periodic`
CrosschainBridgeScout periodic task for OnchainFlowCrew

---

### `TokenBalanceCurator`

**Agent ID:** `MUMS-A-M-04-06`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `onchain_flow_kb`
- `whale_wallet_history_kb`

**Default tasks:**

### `tokenbalancecurator_periodic`
TokenBalanceCurator periodic task for OnchainFlowCrew

---

### `TVLScanner`

**Agent ID:** `MUMS-A-M-04-07`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `onchain_flow_kb`
- `whale_wallet_history_kb`

**Default tasks:**

### `tvlscanner_periodic`
TVLScanner periodic task for OnchainFlowCrew

---

### `MEXCSandwichDetector`

**Agent ID:** `MUMS-A-M-03-01`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `onchain_flow_kb`
- `whale_wallet_history_kb`

**Default tasks:**

### `mexcsandwichdetector_periodic`
MEXCSandwichDetector periodic task for OnchainFlowCrew

---

### `MempoolTapeReader`

**Agent ID:** `MUMS-A-M-03-02`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `onchain_flow_kb`
- `whale_wallet_history_kb`

**Default tasks:**

### `mempooltapereader_periodic`
MempoolTapeReader periodic task for OnchainFlowCrew

---

### `LiquidityFragmentMapper`

**Agent ID:** `MUMS-A-M-04-08`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `onchain_flow_kb`
- `whale_wallet_history_kb`

**Default tasks:**

### `liquidityfragmentmapper_periodic`
LiquidityFragmentMapper periodic task for OnchainFlowCrew

---

### `StablecoinPegSentinel`

**Agent ID:** `MUMS-A-M-04-09`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `onchain_flow_kb`
- `whale_wallet_history_kb`

**Default tasks:**

### `stablecoinpegsentinel_periodic`
StablecoinPegSentinel periodic task for OnchainFlowCrew

---

### `CompetitionBotWatcherFromF10`

**Agent ID:** `MUMS-A-F-04-09`
**Role:** `worker`
**Model tier:** `light`

**Knowledge bases:**

- `numerology_mums_kb`
- `onchain_flow_kb`
- `whale_wallet_history_kb`

**Default tasks:**

### `competitionbotwatcherfromf10_periodic`
CompetitionBotWatcherFromF10 periodic task for OnchainFlowCrew

---

