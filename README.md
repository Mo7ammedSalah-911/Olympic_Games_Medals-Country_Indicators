# Project 7: Olympic Games Medals & Country Indicators

## Question

Which countries win more Olympic medals than their population and wealth would suggest, and what
does Egypt's record look like across the Games? The final table joins every held Summer Games medal
table to the population and GDP of the same year, so the answer is measured per Games, not on a
lifetime total.

## Sources

| Source | What it contains | Main defect | Detail |
|---|---|---|---|
| Wikipedia medal tables, one cached page per Games | Rank, team label, NOC code, gold, silver, bronze and total per team | Three table layouts across the years, ties in rank, host markers, footnotes, and team names that changed (Soviet Union, Unified Team, ROC, United Arab Republic) | `reports/source_evaluation.md` |
| REST Countries v5 | Country codes (alpha-2, alpha-3, IOC), common and official names, region and subregion | Needs a bearer API key for the full paginated list, and the IOC code is missing or duplicated for several teams. The old `data/raw/restcountries_all.json` snapshot holds a deprecation error response, not country data, so the pipeline reads `restcountries_v5_all.json` | `reports/source_evaluation.md` |
| World Bank bulk CSV (SP.POP.TOTL, NY.GDP.MKTP.CD) | One row per country, one column per year, 1960 onward | Four metadata lines before the header, regional aggregates mixed in with countries, and empty or zero cells for recent and small economies | `reports/source_evaluation.md` |

Raw files are never edited: every download is stored under `data/raw/` and verified against
`data/raw/MANIFEST.csv`.

## How to run

Python 3.10 or newer (`matplotlib 3.10.7` needs it). Install the pinned packages, then run one
command:

```bash
python -m pip install -r requirements.txt
python -m src.pipeline
python -m pytest
```

**Offline is the default.** No mode flag means the pipeline reads only the saved raw files, the
cached Wikipedia pages and `config.yaml`; it makes no network request. `data/interim` can be
deleted and the run rebuilds it, including `games_index.csv`.

**Download mode** needs network access. REST Countries v5 requires a key in the environment:

```bash
export RESTCOUNTRIES_API_KEY=...          # PowerShell: $env:RESTCOUNTRIES_API_KEY="..."
python -m src.pipeline --download --stage ingest
```

**Ten-record sample** (the examiner may ask for the download step on a small sample):

```bash
python -m src.pipeline --download --sample 10
```

A sample run writes everything below `data/interim/sample/` and `reports/sample/`, so it can never
overwrite the published dataset. On Windows, `run.bat` does the install, the pipeline, the tests
and the final-data check.

## Row counts

Generated from `reports/row_counts.csv` by `python scripts/fill_readme.py`.

<!-- row-counts-table -->
| Source | Raw rows | Final rows | Rejected rows | Difference |
|---|---:|---:|---:|---:|
| wb_population | 266 | 218 | 48 | 0 |
| wb_gdp | 266 | 218 | 48 | 0 |
| countries_api | 254 | 250 | 4 | 0 |
| medals_parsed | 1431 | 1431 | 0 | 0 |
| medals_stacked | 1431 | 1431 | 0 | 0 |
<!-- /row-counts-table -->

Every row is accounted for: raw = final + rejected with a difference of 0 in every source, and the
rejected rows stay in `data/rejected/` with a `reject_reason` column instead of being deleted.

<!-- final-table-contract
path=data/final/medals_by_games_team.csv
rows=1431
columns=games_year,team_original,team_clean,country_code,mapping_type,rank_raw,rank_clean,gold,silver,bronze,total_raw,host_flag,held_year,total_calc,indicator_available,name_common,region,subregion,population,gdp_usd
-->

## Key cleaning decisions

1. **Missing stays missing.** Population and GDP cells are never filled, imputed or set to zero;
   `indicator_available` records whether a held-year value exists, and rows without one keep their
   medals.
2. **Non-positive indicator values become NaN.** A World Bank zero or negative population or GDP is
   not a real value, so it is blanked and counted in the change log rather than used as a denominator.
3. **Regional aggregates are rejected, not merged.** Rows whose World Bank metadata has no region
   (World, Arab World, income groups) are written to `data/rejected/wb_*_rejected.csv` with the
   reason `aggregate`, so a country ranking never contains an aggregate.
4. **Fuzzy matching is a review queue, not a rule.** `data/interim/fuzzy_review.csv` lists name
   candidates at or above `thresholds.fuzzy_threshold` (90%) with a suggested decision and reason;
   `decision` and `reviewer` stay empty for a person to sign off, and no candidate ever reaches
   `country_code`. At 90% the current data yields 2 candidates (Australia/Australasia both ways),
   both of which the reviewer rejects.
5. **Manual team decisions live in one place.** `config.yaml` holds every mapping the crosswalk
   cannot make: GDR/FRG/EUA to Germany, RAU to Egypt, BRN to Bahrain (REST Countries lists Bahrain's
   IOC code as BHR), CEY to Sri Lanka, RCF and TWN to Taiwan. Teams with no single successor
   (Soviet Union, Unified Team, ROC, Czechoslovakia, Yugoslavia, Mixed team, ...) stay
   `no_current_country` with a written reason in `reports/teams_without_country.csv`.
6. **Ties are real ranks.** A blank rank cell inherits the numeric rank above it; a dash stays
   missing and does not shift the ranks below it.
7. **Only the `*` marker means host.** Dagger and superscript markers are presentational and are
   removed with the footnotes; they do not set `host_flag`.
8. **Dates come from the cached page.** Each Games' opening and closing date is parsed from its
   cached article with explicit `strptime` formats and stored as midnight UTC, because the pages
   give calendar dates with no clock time. 30 of 30 editions parsed; invalid values would be logged
   to `data/rejected/invalid_dates.csv`.

<!-- configured-games-scope -->
The scope set in `config.yaml` is 30 held Summer Games from 1896 through 2024. 4 editions stay out of the medal data: the 1906 Intercalated Games and the cancelled 1916, 1940 and 1944 Games.
<!-- /configured-games-scope -->

## Figures

All six figures are drawn by the pipeline from saved data and saved to `reports/figures/`; the
finding under each one is generated by `src/figures.py` into `reports/visualization_notes.md`.

**Figure 1 — missing values before and after cleaning.**
![Figure 1](reports/figures/figure_1_missingness_before_after.png)
Across 4 World Bank cell groups, mean missingness changed from 5.83% before cleaning to 6.91%
after cleaning.

**Figure 2 — population before and after aggregate removal.**
![Figure 2](reports/figures/figure_2_population_before_after.png)
For 2024, the raw population series has 265 values and the cleaned series has 217 values after
aggregate removal.

**Figure 3 — main merge outcomes.**
![Figure 3](reports/figures/figure_3_merge_counts.png)
The medals-to-countries merge preserved 1431 medal rows: 1372 matched, 59 were left-only, and 109
were right-only.

**Figure 4 — Egypt's medals.**
![Figure 4](reports/figures/figure_4_egypt_medals.png)
Egypt has 41 mapped medals across the 12 Games where it won at least one medal (1928–2024), and the
1960 United Arab Republic row is included through the configured historical mapping.

**Figure 5 — medals against GDP, log scale.**
![Figure 5](reports/figures/figure_5_medals_vs_gdp.png)
The log-log scatter plots 87 country rows for 2024 and excludes 3 with missing, zero or non-finite
GDP or medal values.

**Figure 6 — top 15 countries by medals per million people.**
![Figure 6](reports/figures/figure_6_top15_medals_per_million.png)
In 2024 the top country is New Zealand at 3.781 medals per million people; 15 eligible countries are
shown.

## Limitations

<!-- generated-limitations -->
- World Bank population and GDP observations begin in 1960; earlier values remain missing.
- Tokyo's Games-year label is 2020, but its held year is 2021.
- 17 team mappings have no current country and are excluded from country-level rankings.
- United Arab Republic (RAU) is mapped to Egypt as historical-to-current for Games year(s) 1960.
- The 2024 Wikipedia table parsed 92 rows while the totals row says 91 NOCs; parsed source rows are retained.
<!-- /generated-limitations -->

- Taiwan has no World Bank population or GDP series, so it appears in the medals table but never in
  a per-capita or per-GDP figure.
- Medal counts are the official IOC table, not a re-scoring of stripped medals, so a later
  disqualification is not reflected.
- The dataset cannot say why a country over- or under-performs: it holds no spending, athlete or
  participation data, and medals per million is a ratio of one Games, not a trend.
- Population and GDP are yearly values, so a Games held in July is compared with a full calendar
  year.
- The dates table holds calendar dates only (midnight UTC), not ceremony times or venue offsets.

## Team roles

Six members, one stage each. Each owns the code and the report for that stage.

| # | Member | Role | Files they own |
|---|---|---|---|
| 1 | منة وائل محمد فؤاد | R4 — Cleaning lead (to confirm) | `src/clean.py`, `src/cleaning_utils.py`, `src/team_mapping.py`, `data/rejected/`, `reports/cleaning_changelog.csv`, `reports/teams_without_country.csv` |
| 2 | محمد صلاح محمد احمد | TODO(team): role | TODO(team): files |
| 3 | منه الله شريف عبدالسلام | TODO(team): role | TODO(team): files |
| 4 | كريم عبدالرحمن أحمد | R3 — Scraping & text lead (to confirm) | `src/scrape_medals.py`, `src/text_features.py`, `data/raw/wikipedia/`, `reports/scraping_report.md` |
| 5 | مينا عبدالباقي فرج الله ميخائيل | TODO(team): role | TODO(team): files |
| 6 | عبدالرحمن رضا عبدالله | TODO(team): role | TODO(team): files |

The stage ownership that is not yet assigned covers: R1 files and profiling (`data/raw/`,
`MANIFEST.csv`, `reports/data_quality_report.md`), R2 API and integration
(`src/fetch_restcountries.py`, `src/integrate.py`, `reports/integration_report.md`), R5 dates and
transformation (`src/transform.py`, `src/games_dates.py`, `src/analysis.py`, `src/figures.py`) and
R6 validation and publishing (`src/validate.py`, `src/pipeline.py`, `logs/`, `schedule.md`,
`README.md`).
