<p align="center"><img src="../../assets/readme/f-data-rejected.gif" width="100%" alt="data/rejected/ · Dropped Rows"></p>

[🏠 Project home](../../README.md) · [⬆ Up: data/](../README.md)

Every row the pipeline drops, with a `reject_reason`, plus the failing rows of each validation check. A header-only file means nothing failed.

<h2><img src="../../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

### Rejected input

| File or folder | What it holds |
|---|---|
| `wb_population_rejected.csv` · `wb_gdp_rejected.csv` | 48 rows each. |
| `countries_api_rejected.csv` | 4 country records. |
| `medals_clean_rejected.csv` | Currently empty. |
| `invalid_dates.csv` | Currently empty. |
| `scrape_failures.csv` | Currently empty. |

### Validation failures

| File or folder | What it holds |
|---|---|
| `validation_<check>.csv` | One file per check. All are currently empty. |

<h2><img src="../../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Used by `src/reconcile.py` to prove `raw = final + rejected`.

<h2><img src="../../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

If a validation fails, open the matching file to see the exact rows.
