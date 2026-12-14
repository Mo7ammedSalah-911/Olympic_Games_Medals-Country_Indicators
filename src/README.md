# src/

The pipeline itself, one module per stage: ingestion and scraping, cleaning, team mapping, integration, analysis, validation, figures and logging. `python -m src.pipeline` runs every stage in order.

## What is here

| File | Size |
|---|---|
| `__init__.py` | 25 bytes |
| `analysis.py` | 6,152 bytes |
| `clean.py` | 10,521 bytes |
| `cleaning_figures.py` | 4,416 bytes |
| `cleaning_utils.py` | 4,219 bytes |
| `config.py` | 1,130 bytes |
| `countries_api.py` | 1,849 bytes |
| `country_crosswalk.py` | 1,102 bytes |
| `data_dictionary.py` | 5,999 bytes |
| `fetch_restcountries.py` | 14,825 bytes |
| `figures.py` | 10,977 bytes |
| `games_index.py` | 5,131 bytes |
| `http_utils.py` | 5,085 bytes |
| `ingest_worldbank.py` | 6,866 bytes |
| `integrate.py` | 14,352 bytes |
| `integration_report.py` | 4,008 bytes |
| `logging_setup.py` | 952 bytes |
| `manifest.py` | 2,548 bytes |
| `noc_crosswalk.py` | 2,965 bytes |
| `pipeline.py` | 4,316 bytes |
| `plot_utils.py` | 6,248 bytes |
| `profiling.py` | 8,115 bytes |
| `reconcile.py` | 8,174 bytes |
| `scrape_medals.py` | 30,760 bytes |
| … and 4 more | |

Sub-folders: `__pycache__/`

Kept in step with the pipeline: this folder is written by code, not by hand. If a file here disagrees with a report in `reports/`, the report is right and the file needs a re-run.
