<p align="center"><img src="../assets/readme/f-src.gif" width="100%" alt="src/ · Pipeline Code"></p>

<p align="center"><a href="../README.md">🏠 Project home</a></p>

The pipeline itself. `pipeline.py` runs eight stages in this order: **ingest → scrape → clean → transform → integrate → analysis → validate → figures**.

<h2><img src="../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

### Entry and shared helpers

| File or folder | What it holds |
|---|---|
| `pipeline.py` | Command line entry point. Flags: `--offline` (default), `--download`, `--stage`, `--sample N`. |
| `config.py` | Loads `config.yaml` and exposes `get(section, key)`. |
| `logging_setup.py` | Console and file logging with UTC timestamps (`logs/pipeline.log`). |
| `__init__.py` | Marks the folder as a package. |

### Ingestion and scraping

| File or folder | What it holds |
|---|---|
| `ingest_worldbank.py` | Reads the World Bank bulk CSV archives (population, GDP) and writes country metadata. |
| `fetch_restcountries.py` | REST Countries v5: flattening, code checks and the `cioc`/`cca3` crosswalk. |
| `http_utils.py` | JSON GET with retries, exponential backoff and raw-file registration. |
| `manifest.py` | SHA-256 registration and verification for raw files. |
| `games_index.py` | Builds the index of Summer Games editions. |
| `scrape_medals.py` | Wikipedia medal-table scraper: robots.txt check, delay, local cache, three table layouts. |
| `games_dates.py` | Parses opening and closing dates from the cached pages. |

### Cleaning and mapping

| File or folder | What it holds |
|---|---|
| `clean.py` | Cleans World Bank tables and medal rows; logs rejects and reconciles counts. |
| `cleaning_utils.py` | Change log, reject handling, text normalisation and quality helpers. |
| `text_features.py` | Footnote, host-marker and team-name text rules. |
| `noc_crosswalk.py` | Exact team-name and year lookup for IOC NOC codes. |
| `team_mapping.py` | Maps teams to country codes; writes the fuzzy-match review queue. |
| `profiling.py` | Quality profiles of ingested and parsed tables. |

### Transform, integrate, analyse

| File or folder | What it holds |
|---|---|
| `transform.py` | Reshapes World Bank data to long form, adds `held_year`, stacks medal rows. |
| `integrate.py` | Cardinality-checked left merges; writes the final table and the Egypt case study. |
| `integration_report.py` | Integration report and Figure 3, built from the merge log. |
| `data_dictionary.py` | Builds the data dictionary from the final table. |
| `analysis.py` | Medals per million people and per billion dollars, ranked per Games. |

### Checks and figures

| File or folder | What it holds |
|---|---|
| `validate.py` | Registry of 12 validation checks. |
| `reconcile.py` | Proves `raw = final + rejected` for every source. |
| `figures.py` | Draws the required figures and writes their findings. |
| `cleaning_figures.py` | Missingness and aggregate-removal figures. |
| `plot_utils.py` | Shared plotting helpers. |

### Stand-alone exports (not imported by the pipeline)

| File or folder | What it holds |
|---|---|
| `countries_api.py` | Colab export that downloads a public countries JSON from GitHub. It runs on import; the pipeline uses `fetch_restcountries.py` instead. |
| `country_crosswalk.py` | Colab export kept from the same notebook. |

<h2><img src="../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Reads `data/raw/` and `config.yaml`; writes `data/interim/`, `data/rejected/`, `data/final/`, `reports/` and `logs/`.

<h2><img src="../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

```bash
python -m src.pipeline                      # all stages, offline
python -m src.pipeline --stage validate     # one stage
python -m src.pipeline --download --sample 10
```
