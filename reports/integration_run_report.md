# Integration Run Report

## What works

- Ingested saved World Bank population and GDP ZIP files.
- Cleaned 48 regional/aggregate rows from each World Bank wide table.
- Parsed 1431 medal rows and wrote 1431 cleaned medal rows.
- Wrote `data/interim/indicators_long.csv` with 14388 country-year observations.
- Wrote `data/interim/medals_stacked.csv` with 1431 rows and `total_calc`.
- The first two cleaning figures were generated.

## What is broken

- REST Countries download is blocked by API deprecation and returned no usable country records.
- `countries_api.csv` is missing, so country metadata and merge Figure 3 cannot be generated.
- `medals_by_games_team.csv` is missing, so Egypt's case study, efficiency ranking, and Figures 4-6 cannot be generated.
- The pipeline stops at integration with a missing-dependency or upstream-input error rather than inventing country data.

## Final verification status

- The complete pytest suite passes: 185 tests.
- The default offline pipeline exits successfully and reports the unavailable R2 gate clearly.
- Saved-data validation passes 9 checks and skips only the final-table aggregate check.
- All available row-count differences are zero.
