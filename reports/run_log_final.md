# Final Offline Run Log

## Test result

- `python -m pytest -q`: 185 passed.

## Full run

- `python -m src.pipeline`: completed stage sequence, but R2 integration was skipped because the saved REST Countries response is deprecated and contains no country records.

## Stage results

| Stage | Result | Real evidence |
|---|---|---|
| ingest | Partial | World Bank ZIPs and metadata generated; REST Countries response unavailable |
| scrape | PASS | 30 cached pages; 1431 parsed rows; 0 live requests |
| clean | PASS | 1431 clean rows; 0 medal rejects; 48 population and 48 GDP aggregates rejected |
| transform | PASS | 14388 indicators; 1431 stacked rows |
| integrate | BLOCKED | `data/interim/countries_api.csv` missing |
| analysis | BLOCKED | `data/final/medals_by_games_team.csv` missing |
| validate | PASS | 9 checks passed; 1 final-table check skipped |
| figures | BLOCKED | only Figures 1-2 exist; merge/final data missing |

## Fixes made

- Scrape-stage profiling now uses the active project root, not a fixed repository root.
- The REST Countries deprecation/error JSON is treated as unavailable data, never flattened as countries.
- Explicit German successor mappings and historical no-current-country rules were added to `config.yaml` and `team_mapping.py`.
- Fuzzy candidates now run with `thresholds.fuzzy_threshold` and are written as pending review rows.
- Final-data and gallery scripts were added.

## External blocker

The REST Countries v3.1 endpoint and legacy mirror both returned HTTP API-deprecation JSON. No real country records were downloaded or invented.

Do not use `data/interim/medals_cleaned/`; it is stale and remains untouched.
