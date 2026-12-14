# R5/R6 Audit

## What works

- System Python now runs the declared environment after installing `requirements.txt`.
- `python -m pytest`: 185 tests passed.
- `python -m src.pipeline --help`: works; offline is the default.
- R1 provides `games_index.csv`, both World Bank raw ZIPs and `wb_country_metadata.csv`.
- R3 provides 30 parsed Games files and 1431 parsed medal rows.
- R4 cleaning runs: both World Bank tables have 218 retained countries and 48 aggregate rows rejected.
- R4 writes 1431 cleaned medal rows with zero medal-clean rejections.
- R5 transformation runs: `indicators_long.csv` contains 14388 long rows and `medals_stacked.csv` contains 1431 rows.
- Cleaning Figures 1 and 2 exist in `reports/figures`.
- The stale `data/interim/medals_cleaned/` folder was removed after the audit.

## Broken or not yet available

- The REST Countries endpoint returned the v3 deprecation response as JSON. No `countries_api.csv` or `country_crosswalk.csv` was produced.
- The saved REST response is a blocked/deprecated API response, not real country data; it must not be used as a substitute.
- Because the R2 gate is missing, integration cannot write `medals_by_games_team.csv`, Egypt's case study or the efficiency ranking.
- Figures 3-6 cannot be completed until the integration and R5 analysis outputs exist.
- Data dictionary and README final-table contract remain unavailable until the real final table exists.
- Validation currently cannot run all 10 checks to a real PASS/FAIL result until the R2 final table and indicator mapping are available.

## Ownership

- **R5:** transformation and stacking are complete; final analysis and its three figures are blocked by missing integrated medals.
- **R6:** reconciliation and validation code is present; final publication is blocked by the missing R2 gate.
- **Cross-role:** R2's REST Countries download needs network access and a supported API endpoint/version.

## Baseline commands

- `python -m pytest`: 185 passed after requirements installation.
- `python -m src.pipeline --help`: passed.
- `python -m src.pipeline --download --stage ingest`: attempted; REST Countries returned a deprecation response, so no usable API data was created.
