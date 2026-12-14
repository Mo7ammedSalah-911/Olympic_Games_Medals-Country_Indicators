# data/rejected/

Every row the pipeline dropped, written with a `reject_reason` column, plus the validation failure outputs. The pack requires that rejected rows are never deleted, so that raw = final + rejected reconciles.

## What is here

| File | Size |
|---|---|
| `.gitkeep` | 0 bytes |
| `countries_api_rejected.csv` | 364 bytes |
| `invalid_dates.csv` | 72 bytes |
| `medals_clean_rejected.csv` | 121 bytes |
| `rejected_wb_gdp_raw_aggregates_20261204_180753_850828.csv` | 59,359 bytes |
| `rejected_wb_gdp_raw_unclassified_20261204_180753_862073.csv` | 630 bytes |
| `rejected_wb_population_raw_aggregates_20261204_180753_802764.csv` | 46,629 bytes |
| `rejected_wb_population_raw_unclassified_20261204_180753_814316.csv` | 636 bytes |
| `scrape_failures.csv` | 29 bytes |
| `validation_games_year_status.csv` | 162 bytes |
| `validation_gdp_positive.csv` | 37 bytes |
| `validation_indicator_country_year_unique.csv` | 37 bytes |
| `validation_medal_team_unique.csv` | 162 bytes |
| `validation_no_negative_medals.csv` | 162 bytes |
| `validation_no_regional_aggregates.csv` | 210 bytes |
| `validation_population_positive.csv` | 37 bytes |
| `validation_raw_final_rejected_balance.csv` | 37 bytes |
| `validation_team_country_mapping.csv` | 121 bytes |
| `validation_total_raw.csv` | 162 bytes |
| `wb_gdp_rejected.csv` | 55,601 bytes |
| `wb_population_rejected.csv` | 42,535 bytes |

Kept in step with the pipeline: this folder is written by code, not by hand. If a file here disagrees with a report in `reports/`, the report is right and the file needs a re-run.
