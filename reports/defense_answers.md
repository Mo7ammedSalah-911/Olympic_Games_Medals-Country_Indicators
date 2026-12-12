# Defense Answers

## Q1: Soviet Union and historical team mapping

### Short answer
We keep every Olympic name in `team_original` and map only a unique, reviewable successor. URS, EUN, ROC, TCH, YUG and other teams with no clear single successor remain `no_current_country`; GDR, FRG and EUA are successors of Germany and map to DEU.

### Why
Historical teams can cross modern borders or combine several countries. Guessing a successor would make the medal ranking politically and statistically misleading.

### Show in code
- `src/team_mapping.py`: `build_team_mapping` at lines 57-105.
- `src/team_mapping.py`: `team_mapping_stage` at lines 148-159.
- `src/team_mapping.py`: `write_fuzzy_review` at lines 161-188.
- `config.yaml`: `cleaning.manual_team_mappings` and `cleaning.no_current_country_nocs`.

### What we found
166 team mapping rows exist. 163 are explicitly `no_current_country`. These teams are written to `reports/teams_without_country.csv` when integration runs; they are excluded from the efficiency ranking and counted before exclusion.

### Live demo
`python -m src.pipeline --stage clean`
Then open `data/interim/team_mapping.csv`, `data/interim/fuzzy_review.csv` and `config.yaml`.

**Follow-up variations:** change `thresholds.fuzzy_threshold` and rerun clean; change only an explicit mapping in `config.yaml`; never accept a fuzzy guess as an automatic mapping.

## Q2: Different Wikipedia table layouts

### Short answer
`detect_layout()` classifies by named headers, and `_header_and_columns()` maps names to logical columns. Type 1 has Team/NOC and rank, type 2 uses Nation and rank, and type 3 has no rank.

### Why
Wikipedia layouts changed over time, so fixed column positions are unsafe.

### Show in code
- `src/scrape_medals.py`: `_header_and_columns` at lines 410-447.
- `src/scrape_medals.py`: `detect_layout` at lines 449-463.
- `src/scrape_medals.py`: `extract_layout_type1` at 584-587.
- `src/scrape_medals.py`: `extract_layout_type2` at 589-592.
- `src/scrape_medals.py`: `extract_layout_type3` at 594-598.

### What we found
Parsed-layout row counts: {'type2': 221, 'type1': 1210}. All extractors return `PARSED_COLUMNS`, and the scraper tests prove that contract.

### Live demo
`python -m pytest tests/test_scraper.py -q`
`python -m src.pipeline --stage scrape`

**Follow-up variations:** add a fixture for a new table and change layout detection; rerun only scrape.

## Q3: Population and held-year alignment

### Short answer
Indicators must use the held year, not the Games label. Tokyo 2020 uses 2021. Games before 1960 have no World Bank population or GDP and are marked unavailable.

### Why
Using 2024 population for 1900 or 2020 population for Tokyo would compare medal counts with the wrong economic era.

### Show in code
- `src/transform.py`: `assign_years` at lines 101-164.
- `src/transform.py`: `wide_to_long` at lines 47-78.
- `src/transform.py`: `stack_medals` at lines 167-203.

### What we found
337 stacked medal rows belong to pre-1960 Games and are unavailable. The stacked table contains 1431 rows; Tokyo held year is stored in `held_year`.

### Live demo
`python -m pytest tests/test_transform.py -q`
`python -m src.pipeline --stage transform`

## Q4: Total raw equals gold plus silver plus bronze

### Short answer
`total_raw` is the scraped text and `total_calc` is the integer sum. Check 1 compares them on the stacked medal table.

### Why
Wikipedia footnotes or totals rows can differ from simple medal-cell sums, so validation exposes those discrepancies.

### Show in code
- `src/validate.py`: `check_total_raw` at lines 48-62.
- `src/validate.py`: `run_all` writes `data/rejected/validation_<name>.csv`.

### What we found
The real stacked table has 0 failing rows.
Falling rows are saved to `F:/Faculty/Level4/Data wrangling/Olympic_Games_Medals-Country_Indicators_HNU/Olympic_Games_Medals-Country_Indicators/data/rejected/validation_total_raw.csv` when validation runs.

### Live demo
`python -m src.pipeline --stage validate`
`python -m pytest tests/test_validate.py -q`

## Q5: Why REST Countries requests only selected fields

### Short answer
The API can require `fields`, and the project requests only name, cca2, cca3, cioc, region and subregion. This is smaller, faster and less coupled to unrelated schema.

### Why
It reduces memory and response size and prevents unused fields from becoming an accidental dependency.

### Show in code
- `src/fetch_restcountries.py`: `countries_url` at lines 27-32.
- `src/fetch_restcountries.py`: `flatten_countries` at lines 48-67.
- `src/http_utils.py`: `get_json` at lines 35-98.
- `config.yaml`: `api.fields`, `api.timeout`, `api.retries`, `api.backoff_factor`.

### What we found
The saved REST Countries raw file currently contains a 313-byte deprecation JSON object, not a country list. The exact network command is `python -m src.pipeline --download --stage ingest`.

### Live demo
`python -m pytest tests/test_fetch_restcountries.py tests/test_http_utils.py -q`
`python -m src.pipeline --download --stage ingest`

## Q6: Why medals versus GDP uses log scales

### Short answer
GDP and medal totals span very different magnitudes. Log scales keep the many small and middle countries visible instead of compressing them beside the largest economies.

### Why
The chart uses positive GDP and medal values only. Zero or missing values are excluded and counted in the visualization notes.

### Show in code
- `src/plot_utils.py`: `save_scatter_plot` at lines 96-139.
- `src/figures.py`: `_make_gdp_figure`.
- `src/figures.py`: `make_all_figures` at lines 197-222.

### What we found
The live GDP scatter is pending the missing REST Countries integration gate. The plot helper is already tested to drop zero and missing log-incompatible values.

### Live demo
`python -m pytest tests/test_figures.py -q`
`python -m src.pipeline --stage figures`
