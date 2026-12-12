# Project 7: Olympic Games Medals & Country Indicators

## Question

How do Olympic medal totals relate to participating countries' population and GDP, and what does the historical pattern look like for Egypt?

<!-- configured-games-scope -->
All held Summer Games from 1896 through 2024 are currently in scope because the instructor's personal twist range is not yet known; `config.yaml` has `twist.games_range.start` and `twist.games_range.end` set to `null`.
<!-- /configured-games-scope -->

## Sources

| Source | Use | Important limitation |
|---|---|---|
| Wikipedia Summer Olympics medal tables | Per-Games medal tables, parsed from cached HTML | Historical table layouts vary; one page's declared NOC total does not agree with the parsed row count. |
| World Bank population and GDP bulk CSVs | Country indicators aligned to each Games' held year | Historical indicator coverage is limited; missing values are retained. |
| REST Countries v5 | Current country names, regions and exact country-code crosswalk | A complete paginated dataset requires a bearer API key; missing or duplicated IOC codes are never guessed. |

Raw downloads are retained in `data/raw/` and verified against `data/raw/MANIFEST.csv`. The pipeline does not edit existing raw source files.

## How to run

From the project root, install the pinned packages and run the offline pipeline:

```powershell
python -m pip install -r requirements.txt
python -m src.pipeline
python -m src.pipeline --stage validate
python -m pytest
```

No mode flag means offline; all required saved source files must be valid. To download REST Countries v5, set `RESTCOUNTRIES_API_KEY` in the environment and run `python -m src.pipeline --download --stage ingest` on a machine with network access. The deprecated v3 JSON is kept untouched; the v5 snapshot is stored separately and registered in the manifest.

## Row counts

Generated from `reports/row_counts.csv` by `python scripts/fill_readme.py`.

<!-- row-counts-table -->
| Source | Raw rows | Final rows | Rejected rows | Difference |
|---|---:|---:|---:|---:|
| Pending pipeline run | Pending | Pending | Pending | Pending |
<!-- /row-counts-table -->

<!-- final-table-contract
path=data/final/medals_by_games_team.csv
rows=pending
columns=pending
-->

## Key cleaning decisions

- Missing population and GDP values stay missing; they are not imputed or changed to zero.
- Medal counts that cannot be converted to whole numbers are rejected with a reason.
- World Bank aggregates are identified from empty metadata `Region` values and written to rejected files.
- Country-code overrides, including the World Bank Kosovo code, are explicit in `config.yaml`.
- Team-to-country mappings use exact crosswalk matches; ambiguous historical teams remain unmapped.
- Fuzzy matching is not applied automatically; the configured threshold is a candidate-review cutoff, not an automatic acceptance rule, because weak text matches can assign the wrong country.
- Ranking uses computed medal totals and a configurable minimum population so very small populations do not dominate.
- Only the source `*` marker sets `host_flag`; dagger-style markers remain presentational and do not indicate a host.
- `rank_clean` retains numeric ranks, treats an empty rank as a tie with the previous numeric rank, and leaves non-numeric ranks such as `–` missing without shifting later values.
- United Arab Republic (`RAU`, 1960) maps to Egypt (`EGY`) as `historical_to_current` for the Egypt case study.

## Figures

The pipeline generates the cleaning missingness comparison, population-before/after-cleaning plot, merge-outcome chart, Egypt medal history, medals-versus-GDP log-log scatter, and medals-per-million ranking. Titles, units, ordering, exclusions and findings are recorded with the generated figures in `reports/figures/` and `reports/visualization_notes.md`.

## Limitations

<!-- generated-limitations -->
- World Bank population and GDP coverage starts in 1960; Games before 1960 retain unavailable indicators.
- Tokyo is labeled as the 2020 Games but was held in 2021, so indicator alignment uses held year 2021.
- Historical teams without a current country are excluded from country-level rankings.
- United Arab Republic (RAU, 1960) is configured as a historical-to-current mapping to Egypt; the Egypt case study includes it after successful country integration.
- The 2024 Wikipedia parsed table contains 92 team rows while the totals row says 91 NOCs; the parsed source rows are retained.
- REST Countries data was unavailable when this copy was verified, so the R2 integration and final publication are not complete.
<!-- /generated-limitations -->

## Team roles

| Member | Role |
|---|---|
| <<FILL name>> | R1 — Files & Profiling Lead |
| <<FILL name>> | R2 — API & Integration Lead |
| <<FILL name>> | R3 — Scraping & Text Lead |
| <<FILL name>> | R4 — Cleaning Lead |
| <<FILL name>> | R5 — Dates & Transformation Lead |
| <<FILL name>> | R6 — Validation & Publishing Lead |
