# Source Evaluation

## Wikipedia Summer Olympics medal tables

**Reliability.** The cached pages provide the historical Games-year medal tables used by this project, but they are community-maintained rather than a versioned official data API. The offline run parsed all 30 in-scope cached pages and recorded no page failures. Totals-row checks make discrepancies visible instead of altering source data.

**Readability.** Table headings are readable, but structures vary. Header-based parsing classified 22 pages as `type1` (Team/NOC plus Rank) and 8 as `type2` (Nation plus Rank); the test fixtures also cover `type3` tables without Rank. The parser writes the same 11-column schema regardless of source layout.

**Cleanliness and observed defects.** Code-derived profiling found 5 team labels with footnote markers and 165 with special markers; those marks remain in `team_raw` and are represented separately in clean text and flags. No cached team cell contained an explicit parenthetical NOC code. A separate exact, year-aware published crosswalk now resolves all 1,431 parsed rows; the 1908 and 1912 Russian Empire entries use the source's alphanumeric code `RU1`. The 2024 table yielded 92 rows while its totals row says 91 NOCs; medal sums did not produce a warning, and all rows were retained. The 1904 page produced 8 rows, matching its declared count, with no medal-sum discrepancy. These observations are recorded in `reports/scraping_report.md` and `reports/data_quality_report.md`.

**Longevity.** The project stores a cached HTML page per Games year and records source metadata on live download. This supports repeatable offline parsing. Wikipedia markup may still change, so header-based layout handling, failure records, totals checks, and fixtures are important safeguards.

**Why chosen.** Per-Games tables provide medal results with historical team identities needed for the project time series. A local cache, a stable parsed schema, and explicit handling of markers and totals support an auditable workflow. The supplemental code crosswalk is described below.

## Published IOC country-code list (supplemental reference)

**Reliability.** The project stores a UTF-8 snapshot in `data/reference/noc_code_crosswalk.csv`, sourced from the published [List of IOC country codes](https://en.wikipedia.org/wiki/List_of_IOC_country_codes). It includes current and historical team codes; year-specific Games pages are recorded as source URLs for labels whose code depends on the Games edition.

**Readability and cleanliness.** The reference is flattened to `team_name`, `noc_code`, year bounds, priority, source URL, and source note. The parser performs exact normalized-name and year-range matching, uses the highest-priority applicable entry, and logs conflicts instead of guessing. It does not alter `team_raw` or map historical teams to modern countries.

**Observed limitations.** The list is a secondary compilation, and historical aliases may use different codes by year. The scraper prefers the year-specific source entry; unresolved names and conflicts stay blank. The historical `RU1` value is retained as a three-character code even though it contains a digit.

**Why chosen.** The reference covers legacy designations absent from a current-country API, including URS, GDR, EUN, AIN, and ZZX. A separate snapshot makes the exact code assignment repeatable offline and leaves downstream country integration to Role 4.

## REST Countries v5

**Reliability.** The pipeline reads the v5 snapshot saved at `data/raw/restcountries_v5_all.json`
(250 country objects) and, in download mode, calls `https://api.restcountries.com/countries/v5`
with the configured field list, a bearer key from `RESTCOUNTRIES_API_KEY`, five retries and a
timeout. A live request without a key fails cleanly and the run stops instead of continuing with a
partial crosswalk. The older `data/raw/restcountries_all.json` snapshot is kept as evidence only:
it holds a `countries.version_deprecated` error response, not country data, and no stage reads it.

**Readability.** v5 nests the fields the project needs: `names.common`, `names.official`,
`codes.alpha_2`, `codes.alpha_3`, `codes.cioc`, `region` and `subregion`. Ingestion flattens that
into `data/interim/countries_api.csv`, and `country_crosswalk.csv` carries `cioc`, `cca3`, `cca2`
and both names.

**Cleanliness and observed defects.** Of the 254 rows read, 4 are rejected because they carry no
usable alpha-3 code, leaving 250. The IOC code is empty for several entries and is never derived
from the ISO code, so those teams stay unmapped until `config.yaml` states a decision. Observed
mismatches that the crosswalk cannot resolve are listed in `reports/country_crosswalk_report.md`;
Bahrain is the clearest case, because its IOC code in this API is `BHR` while the medal tables print
`BRN`.

**Longevity.** The versioned endpoint is stable while v5 lives, but v3 was already retired, so the
raw snapshot is retained and the whole pipeline runs offline from it. A future v6 would need one
adapter in `src/fetch_restcountries.py`.

**Why chosen.** It is the only source here that gives region, subregion and the IOC code, which the
integration and the per-capita analysis both need. The explicit crosswalk exposes its gaps instead
of silently assigning historical teams to modern countries.

## World Bank population and GDP

The official bulk CSV ZIP endpoints provide population (`SP.POP.TOTL`) and GDP (`NY.GDP.MKTP.CD`). Offline ingestion skips the configured metadata rows, removes empty `Unnamed` columns, and writes the full country metadata table for downstream mapping. The generated population and GDP tables each contain 266 rows and 70 columns. The series begins in 1960, so earlier held Games have no observations; missing country-year values remain missing rather than being imputed.
