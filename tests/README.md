<p align="center"><img src="../assets/readme/f-tests.gif" width="100%" alt="tests/ · Pipeline Tests"></p>

<p align="center"><a href="../README.md">🏠 Project home</a></p>

Pytest suite for the code in `src/`. All 254 tests passed when this README was written.

<h2><img src="../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

### Ingestion and scraping

| File or folder | What it holds |
|---|---|
| `test_ingest_worldbank.py` · `test_fetch_restcountries.py` · `test_http_utils.py` · `test_manifest.py` | Downloads, retries and hashes. |
| `test_scraper.py` · `test_games_index.py` | Parsers and the Games index. |

### Cleaning and integration

| File or folder | What it holds |
|---|---|
| `test_clean.py` · `test_text_features.py` · `test_noc_crosswalk.py` · `test_team_mapping.py` · `test_fuzzy_review.py` | Text rules and team mapping. |
| `test_transform.py` · `test_integrate.py` · `test_reconcile.py` | Reshaping, merges and row balance. |

### Analysis, checks and outputs

| File or folder | What it holds |
|---|---|
| `test_analysis.py` · `test_validate.py` · `test_data_dictionary.py` · `test_profiling.py` | Ratios, checks and dictionary. |
| `test_figures.py` · `test_figures_gallery.py` | Figures and gallery. |
| `test_config.py` · `test_logging.py` · `test_pipeline.py` | Configuration, logging and CLI. |
| `fixtures/` | Small HTML inputs. [Details](fixtures/README.md) |

<h2><img src="../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Guards `src/`.

<h2><img src="../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

```bash
python -m pytest
```
