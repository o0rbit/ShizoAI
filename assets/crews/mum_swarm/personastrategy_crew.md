# PersonaStrategyCrew (MuM's)

> Crew ID: `MUMS-C-C-10`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B01_sentiment_read, B02_quant_read, B03_akel_forecast`
> Agent count: 9
> KBs: `numerology_mums_kb`, `persona_library_kb`, `sentiment_history_kb`
> Re-distributed from: `F-07 NewsDesk + F-02 SentimentIntelligence`

---

### `RSSHubCurator`

**Agent ID:** `MUMS-A-F-07-01`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `persona_library_kb`
- `sentiment_history_kb`

**Default tasks:**

### `rsshubcurator_periodic`
RSSHubCurator periodic task for PersonaStrategyCrew

---

### `CrisisNewsClassifier`

**Agent ID:** `MUMS-A-F-07-04`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `persona_library_kb`
- `sentiment_history_kb`

**Default tasks:**

### `crisisnewsclassifier_periodic`
CrisisNewsClassifier periodic task for PersonaStrategyCrew

---

### `MultilingualNewsTranslator`

**Agent ID:** `MUMS-A-F-07-05`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `persona_library_kb`
- `sentiment_history_kb`

**Default tasks:**

### `multilingualnewstranslator_periodic`
MultilingualNewsTranslator periodic task for PersonaStrategyCrew

---

### `CrossSourceSentimentFuser`

**Agent ID:** `MUMS-A-F-02-09`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `persona_library_kb`
- `sentiment_history_kb`

**Default tasks:**

### `crosssourcesentimentfuser_periodic`
CrossSourceSentimentFuser periodic task for PersonaStrategyCrew

---

### `FearGreedCurator`

**Agent ID:** `MUMS-A-F-02-06`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `persona_library_kb`
- `sentiment_history_kb`

**Default tasks:**

### `feargreedcurator_periodic`
FearGreedCurator periodic task for PersonaStrategyCrew

---

### `GoogleTrendsScout`

**Agent ID:** `MUMS-A-F-02-07`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `persona_library_kb`
- `sentiment_history_kb`

**Default tasks:**

### `googletrendsscout_periodic`
GoogleTrendsScout periodic task for PersonaStrategyCrew

---

### `GeopoliticalEventReader`

**Agent ID:** `MUMS-A-F-02-08`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `persona_library_kb`
- `sentiment_history_kb`

**Default tasks:**

### `geopoliticaleventreader_periodic`
GeopoliticalEventReader periodic task for PersonaStrategyCrew

---

### `WhaleWalletWatcher`

**Agent ID:** `MUMS-A-F-02-04`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `persona_library_kb`
- `sentiment_history_kb`

**Default tasks:**

### `whalewalletwatcher_periodic`
WhaleWalletWatcher periodic task for PersonaStrategyCrew

---

### `MempoolWhaleSpotter`

**Agent ID:** `MUMS-A-F-02-05`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `persona_library_kb`
- `sentiment_history_kb`

**Default tasks:**

### `mempoolwhalespotter_periodic`
MempoolWhaleSpotter periodic task for PersonaStrategyCrew

---

