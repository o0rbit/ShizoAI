# AlpacaArenaCrew (MuM's)

> Crew ID: `MUMS-C-C-12`
> Owner MCP: see `MUMS_BUNDLE_TOOL_MAP.yaml`
> Bundles: `B02_quant_read, B03_akel_forecast, B04_backtest_paper`
> Agent count: 9
> KBs: `numerology_mums_kb`, `alphaarena_competition_kb`, `forecast_lifecycle_kb`
> Re-distributed from: `C-05 AkelForecast`

---

### `TrainingDataCurator`

**Agent ID:** `MUMS-A-C-05-03`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `alphaarena_competition_kb`
- `forecast_lifecycle_kb`

**Default tasks:**

### `trainingdatacurator_periodic`
TrainingDataCurator periodic task for AlpacaArenaCrew

---

### `HyperparameterSweeper`

**Agent ID:** `MUMS-A-C-05-04`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `alphaarena_competition_kb`
- `forecast_lifecycle_kb`

**Default tasks:**

### `hyperparametersweeper_periodic`
HyperparameterSweeper periodic task for AlpacaArenaCrew

---

### `ForecastEnsembleBuilder`

**Agent ID:** `MUMS-A-C-05-11`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `alphaarena_competition_kb`
- `forecast_lifecycle_kb`

**Default tasks:**

### `forecastensemblebuilder_periodic`
ForecastEnsembleBuilder periodic task for AlpacaArenaCrew

---

### `ForecastConfidenceScorer`

**Agent ID:** `MUMS-A-C-05-12`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `alphaarena_competition_kb`
- `forecast_lifecycle_kb`

**Default tasks:**

### `forecastconfidencescorer_periodic`
ForecastConfidenceScorer periodic task for AlpacaArenaCrew

---

### `ForecastFailureReviewer`

**Agent ID:** `MUMS-A-C-05-13`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `alphaarena_competition_kb`
- `forecast_lifecycle_kb`

**Default tasks:**

### `forecastfailurereviewer_periodic`
ForecastFailureReviewer periodic task for AlpacaArenaCrew

---

### `ForecastReplayer`

**Agent ID:** `MUMS-A-C-05-14`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `alphaarena_competition_kb`
- `forecast_lifecycle_kb`

**Default tasks:**

### `forecastreplayer_periodic`
ForecastReplayer periodic task for AlpacaArenaCrew

---

### `ForecastArchiveCurator`

**Agent ID:** `MUMS-A-C-05-15`
**Role:** `worker`
**Model tier:** `medium`

**Knowledge bases:**

- `numerology_mums_kb`
- `alphaarena_competition_kb`
- `forecast_lifecycle_kb`

**Default tasks:**

### `forecastarchivecurator_periodic`
ForecastArchiveCurator periodic task for AlpacaArenaCrew

---

### `ForecastHandoffContractAuthor`

**Agent ID:** `MUMS-A-C-05-16`
**Role:** `owner`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `alphaarena_competition_kb`
- `forecast_lifecycle_kb`

**Default tasks:**

### `forecasthandoffcontractauthor_periodic`
ForecastHandoffContractAuthor periodic task for AlpacaArenaCrew

---

### `ForecastDriftPostMortem`

**Agent ID:** `MUMS-A-C-05-18`
**Role:** `worker`
**Model tier:** `heavy`

**Knowledge bases:**

- `numerology_mums_kb`
- `alphaarena_competition_kb`
- `forecast_lifecycle_kb`

**Default tasks:**

### `forecastdriftpostmortem_periodic`
ForecastDriftPostMortem periodic task for AlpacaArenaCrew

---

