<p align="center"><img src="../../assets/readme/f-data-interim.gif" width="100%" alt="data/interim/ · Working Files"></p>

[🏠 Project home](../../README.md) · [⬆ Up: data/](../README.md)

Intermediate tables. All of them can be rebuilt from `raw/` by running the pipeline.

<h2><img src="../../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

### Games and scraping

| File or folder | What it holds |
|---|---|
| `games_index.csv` | 34 editions, including the 4 that are excluded. |
| `games_dates.csv` | Opening and closing dates of the 30 held Games. |
| `medals_parsed/` | Scraped rows per Games. [Details](medals_parsed/README.md) |
| `medals_clean/` | Cleaned rows per Games. [Details](medals_clean/README.md) |
| `medals_clean.csv` | All cleaned rows (1,431). |
| `medals_stacked.csv` | Cleaned rows plus `held_year`, `total_calc`, `indicator_available`. |
| `medals_text_features.csv` | Text flags and normalised team names. |

### Countries and teams

| File or folder | What it holds |
|---|---|
| `countries_api.csv` | 250 countries from REST Countries. |
| `country_crosswalk.csv` | IOC, alpha-3 and alpha-2 codes with status. |
| `team_inventory.csv` | 166 distinct teams and the Games they appear in. |
| `team_mapping.csv` | Team to country code, with mapping type and note. |
| `fuzzy_review.csv` | Name-match candidates waiting for a human decision. |
| `fuzzy_mapping_comparison.csv` | Best fuzzy match per team, for comparison. |

### World Bank

| File or folder | What it holds |
|---|---|
| `wb_population_raw.csv` · `wb_gdp_raw.csv` | 266 rows, one column per year. |
| `wb_population_clean_wide.csv` · `wb_gdp_clean_wide.csv` | 218 rows after removing aggregates. |
| `wb_country_metadata.csv` | Region and income group per code. |
| `indicators_long.csv` | 14,388 country-year observations. |
| `merge_log.json` | Row counts and match counts for both merges. |

### Other

| File or folder | What it holds |
|---|---|
| `_archive/` | Note about old duplicate files. [Details](_archive/README.md) |

<h2><img src="../../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Filled by the scrape, clean, transform and integrate stages.

<h2><img src="../../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

Safe to delete the generated CSVs and rebuild with `python -m src.pipeline`.
