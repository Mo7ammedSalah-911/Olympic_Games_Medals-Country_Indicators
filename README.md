<p align="center"><img src="assets/readme/olympic_pipeline.gif" width="100%" alt="Olympic Games data pipeline: World Bank, REST Countries and Wikipedia flow through cleaning, transformation, integration, analysis, validation and figures into a Streamlit dashboard"></p>

<h1 align="center">Olympic Games Medals &amp; Country Indicators</h1>
<p align="center">Which countries win more medals than their population and wealth would suggest?<br>A reproducible data wrangling pipeline over every Summer Games from 1896 to 2024.</p>

<p align="center">
<img alt="Python" src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white">
<img alt="pandas" src="https://img.shields.io/badge/pandas-2.3-150458?logo=pandas&logoColor=white">
<img alt="Streamlit" src="https://img.shields.io/badge/Streamlit-1.65-FF4B4B?logo=streamlit&logoColor=white">
<img alt="Tests" src="https://img.shields.io/badge/tests-254%20%2B%2039%20passing-2DD4A7">
</p>

<p align="center">
<a href="#overview">Overview</a> · <a href="#pipeline">Pipeline</a> · <a href="#sources">Sources</a> · <a href="#dashboard">Dashboard</a> · <a href="#results">Findings</a> · <a href="#start">Getting started</a> · <a href="#structure">Structure</a> · <a href="#quality">Quality</a> · <a href="#limits">Limitations</a> · <a href="#docs">Docs</a>
</p>

| 🏟️ Summer Games | 🧾 Team rows | 🏅 Medals | 🌍 Countries | ✅ Validation checks |
|:---:|:---:|:---:|:---:|:---:|
| **30** | **1,431** | **17,915** | **141** | **12 / 12** |

<a id="overview"></a>

<h2><img src="assets/readme/h-overview.gif" width="100%" alt="Project Overview"></h2>

This project joins each Summer Games medal table to the **population and GDP of the year the Games were held**, so performance is measured per Games and not only as a lifetime total. It also follows Egypt's record across the Games.

It answers three questions:

1. Who wins the most medals, and how has that changed since 1896?
2. Who wins the most **per million people** and **per billion US$** of GDP?
3. What does Egypt's Olympic record look like?

<!-- configured-games-scope -->
The scope set in `config.yaml` is 30 held Summer Games from 1896 through 2024. 4 editions stay out of the medal data: the 1906 Intercalated Games and the cancelled 1916, 1940 and 1944 Games.
<!-- /configured-games-scope -->

<a id="pipeline"></a>

<h2><img src="assets/readme/h-pipeline.gif" width="100%" alt="Data Pipeline"></h2>

One command, `python -m src.pipeline`, runs eight stages:

| # | Stage | What happens | Main output |
|:-:|---|---|---|
| 1 | **ingest** | World Bank CSVs and the REST Countries snapshot | `data/interim/` |
| 2 | **scrape** | Medal tables parsed from 30 cached Wikipedia pages | `data/interim/medals_parsed/` |
| 3 | **clean** | Types, missing values, aggregates, team mapping | `data/interim/medals_clean/` |
| 4 | **transform** | Long-form indicators, `held_year`, stacked medals | `medals_stacked.csv` |
| 5 | **integrate** | Two cardinality-checked left merges | `data/final/` |
| 6 | **analysis** | Medals per million and per billion US$ | `efficiency_ranking.csv` |
| 7 | **validate** | 12 checks and row reconciliation | `reports/validation_report.md` |
| 8 | **figures** | Six figures and their findings | `reports/figures/` |

<a id="sources"></a>

<h2><img src="assets/readme/h-sources.gif" width="100%" alt="Data Sources"></h2>

| Source | Method | Provides | Main difficulty |
|---|---|---|---|
| **Wikipedia** medal tables | Web scraping, cached | Rank, team, NOC code, gold, silver, bronze | Changing table layouts, ties, footnotes, historical team names |
| **REST Countries v5** | REST API | Country codes, names, region, subregion | Needs an API key; some IOC codes are missing |
| **World Bank** `SP.POP.TOTL`, `NY.GDP.MKTP.CD` | Bulk CSV | Population and GDP from 1960 | Metadata lines, regional aggregates, empty cells |

Raw files are never edited. Downloads are registered in `data/raw/MANIFEST.csv` with their SHA-256. More detail: [`reports/source_evaluation.md`](reports/source_evaluation.md).

<a id="dashboard"></a>

<h2><img src="assets/readme/h-dashboard.gif" width="100%" alt="Streamlit Dashboard"></h2>

The dashboard is built with **Streamlit** and Plotly and reads only the pipeline's own output.

```bash
cd streamlit_app
pip install -r requirements.txt
streamlit run app.py
```

<table>
<tr><td width="50%"><b>Overview</b><br><img src="screenshots/streamlit/overview.png" alt="Overview page"></td><td width="50%"><b>Egypt case study</b><br><img src="screenshots/streamlit/egypt.png" alt="Egypt page"></td></tr>
<tr><td><b>Wealth and population</b><br><img src="screenshots/streamlit/wealth.png" alt="Wealth page"></td><td><b>Country comparison</b><br><img src="screenshots/streamlit/compare.png" alt="Compare page"></td></tr>
<tr><td><b>Explore the Games</b><br><img src="screenshots/streamlit/explore.png" alt="Explore page"></td><td><b>Data quality</b><br><img src="screenshots/streamlit/quality.png" alt="Quality page"></td></tr>
<tr><td><b>Data explorer</b><br><img src="screenshots/streamlit/explorer.png" alt="Explorer page"></td><td><b>Details</b><br><br>Sidebar filters persist across pages. Missing values show as <i>No data</i>, never zero.<br><br><a href="streamlit_app/README.md">Dashboard documentation →</a></td></tr>
</table>

<a id="results"></a>

<h2><img src="assets/readme/h-results.gif" width="100%" alt="Findings and Figures"></h2>

| Rank | All-time medals (mapped countries) | | 2024 medals per million people | |
|:-:|---|--:|---|--:|
| 1 | United States | 2,783 | New Zealand | 3.78 |
| 2 | Germany | 1,435 | Bahrain | 2.52 |
| 3 | United Kingdom | 991 | Jamaica | 2.11 |
| 4 | France | 829 | Hungary | 1.99 |
| 5 | China | 727 | Australia | 1.95 |

Germany includes East, West and United Team rows. Teams with no single successor, such as the Soviet Union, are not in country rankings. The per-million ranking only covers countries with at least 1,000,000 people.

**Egypt:** 41 medals across the 12 Games where it won at least one (1928–2024), with its highest count, 6, at the 2020 Games. The 1960 United Arab Republic row is included.

<table>
<tr><td width="50%" valign="top"><b>Missing values</b><br><img src="reports/figures/figure_1_missingness_before_after.png" alt="Missing values"><br><sub>World Bank mean missingness: 5.83% before cleaning, 6.91% after.</sub></td><td width="50%" valign="top"><b>Aggregate removal</b><br><img src="reports/figures/figure_2_population_before_after.png" alt="Aggregate removal"><br><sub>2024 population values: 265 raw, 217 after removing aggregates.</sub></td></tr>
<tr><td width="50%" valign="top"><b>Merge outcomes</b><br><img src="reports/figures/figure_3_merge_counts.png" alt="Merge outcomes"><br><sub>1,431 medal rows kept: 1,372 matched, 59 left-only, 109 right-only.</sub></td><td width="50%" valign="top"><b>Egypt</b><br><img src="reports/figures/figure_4_egypt_medals.png" alt="Egypt"><br><sub>41 medals across 12 medal-winning Games.</sub></td></tr>
<tr><td width="50%" valign="top"><b>Medals against GDP</b><br><img src="reports/figures/figure_5_medals_vs_gdp.png" alt="Medals against GDP"><br><sub>87 countries plotted for 2024; 3 excluded.</sub></td><td width="50%" valign="top"><b>Per million people</b><br><img src="reports/figures/figure_6_top15_medals_per_million.png" alt="Per million people"><br><sub>New Zealand leads 2024 at 3.781.</sub></td></tr>
</table>

<a id="start"></a>

<h2><img src="assets/readme/h-start.gif" width="100%" alt="Getting Started"></h2>

**Requirements:** Python 3.10 or newer.

```bash
git clone https://github.com/Mo7ammedSalah-911/Olympic_Games_Medals-Country_Indicators.git
cd Olympic_Games_Medals-Country_Indicators
python -m pip install -r requirements.txt
python -m src.pipeline
python -m pytest
```

On Windows, `run.bat` creates the virtual environment, runs the pipeline and the tests, and checks `data/final`.

| Mode | Command | Note |
|---|---|---|
| Offline (default) | `python -m src.pipeline` | Uses saved files only; no network |
| One stage | `python -m src.pipeline --stage validate` | Any of the eight stage names |
| Sample download | `python -m src.pipeline --download --sample 10` | Writes to `sample/` folders |
| Full ingest download | `python -m src.pipeline --download --stage ingest` | Needs `RESTCOUNTRIES_API_KEY` |

```bash
export RESTCOUNTRIES_API_KEY=...        # PowerShell: $env:RESTCOUNTRIES_API_KEY="..."
```

Scheduling a weekly run is described in [`schedule.md`](schedule.md). Settings such as scope, thresholds and manual team mappings are in [`config.yaml`](config.yaml).

<a id="structure"></a>

<h2><img src="assets/readme/h-structure.gif" width="100%" alt="Repository Structure"></h2>

```text
.
├── src/             pipeline code
├── streamlit_app/   Streamlit dashboard
├── data/            raw · reference · interim · rejected · final
├── reports/         quality, integration and validation evidence
├── tests/           pipeline tests
├── scripts/         verification helpers
├── notebooks/       exploration only
├── logs/            run logs
├── docs/            audit and defense notes
├── Documents/       course pack and team plan
├── screenshots/     app captures
├── landing/         static landing page
├── dashboard/       static HTML dashboard (older data copy)
├── powerbi/         archived earlier report
└── assets/readme/   README animations
```

| Folder | Responsible for |
|---|---|
| [`src/`](src/README.md) | Running every pipeline stage |
| [`streamlit_app/`](streamlit_app/README.md) | The interactive dashboard |
| [`data/`](data/README.md) | All inputs, working files and outputs |
| [`reports/`](reports/README.md) | Evidence of what each stage did |
| [`tests/`](tests/README.md) | Guarding the code |
| [`scripts/`](scripts/README.md) | Extra checks and generators |
| [`notebooks/`](notebooks/README.md) | Exploration |
| [`logs/`](logs/README.md) | Run history |
| [`docs/`](docs/README.md) | Project documents |
| [`Documents/`](Documents/README.md) | Course material |
| [`screenshots/`](screenshots/README.md) | Images |
| [`landing/`](landing/README.md) | Project front page |
| [`dashboard/`](dashboard/README.md) | Offline HTML pages |
| [`powerbi/`](powerbi/README.md) | Archive |
| [`assets/readme/`](assets/readme/README.md) | README artwork |

<a id="quality"></a>

<h2><img src="assets/readme/h-quality.gif" width="100%" alt="Data Quality"></h2>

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

Every source satisfies **raw = final + rejected**. Dropped rows stay in `data/rejected/` with a `reject_reason`.

<!-- final-table-contract
path=data/final/medals_by_games_team.csv
rows=1431
columns=games_year,team_original,team_clean,country_code,mapping_type,rank_raw,rank_clean,gold,silver,bronze,total_raw,host_flag,held_year,total_calc,indicator_available,name_common,region,subregion,population,gdp_usd
-->

### Cleaning rules

1. **Missing stays missing.** Population and GDP are never imputed or set to zero.
2. **Zero or negative indicators become missing**, so they are never used as a denominator.
3. **Regional aggregates are rejected**, for example World or income groups.
4. **Fuzzy matching is only a review queue** (threshold 90%). It never assigns a country code by itself.
5. **Manual team decisions live in `config.yaml`**, for example GDR, FRG and EUA to Germany, and RAU to Egypt.
6. **Ties keep the same rank.** A blank rank inherits the one above; a dash stays missing.
7. **Only `*` marks the host.**
8. **Games dates come from the cached pages** and are stored as UTC midnight.

<a id="limits"></a>

<h2><img src="assets/readme/h-limits.gif" width="100%" alt="Limitations"></h2>

<!-- generated-limitations -->
- World Bank population and GDP observations begin in 1960; earlier values remain missing.
- Tokyo's Games-year label is 2020, but its held year is 2021.
- 17 team mappings have no current country and are excluded from country-level rankings.
- United Arab Republic (RAU) is mapped to Egypt as historical-to-current for Games year(s) 1960.
- The 2024 Wikipedia table parsed 92 rows while the totals row says 91 NOCs; parsed source rows are retained.
<!-- /generated-limitations -->

- Taiwan has no World Bank series, so it has no per-capita or per-GDP figure.
- Later disqualifications may not be reflected.
- The data holds no spending or athlete counts, so it cannot explain *why* a country over or under performs.
- Population and GDP are yearly values.

<a id="docs"></a>

<h2><img src="assets/readme/h-docs.gif" width="100%" alt="Documentation"></h2>

| Document | Read it for |
|---|---|
| [Validation report](reports/validation_report.md) | The 12 checks |
| [Integration report](reports/integration_report.md) | Merge counts and unmatched rows |
| [Source evaluation](reports/source_evaluation.md) | Why these sources |
| [Decisions](reports/decisions.md) | Choices made along the way |
| [Team work-split plan](Documents/Project7_Team_Split_Plan.md) | Six roles and file contracts |
| [Defense pack](docs/DEFENSE_PACK.md) | Preparation notes |

**Team of six, split by stage:** R1 files and profiling · R2 API and integration · R3 scraping and text · R4 cleaning · R5 dates and transformation · R6 validation and publishing.
