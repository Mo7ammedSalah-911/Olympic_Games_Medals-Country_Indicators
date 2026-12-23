# Decisions

- The personal twist range is unknown, so `twist.games_range.start` and `.end` remain `null`. `games_index.csv` contains all Summer Games and is generated with all held Games in scope until the range is supplied.
- The scraper contact address is configured in `scraper.user_agent`.
- World Bank official API bulk CSV endpoints were used: `https://api.worldbank.org/v2/country/all/indicator/{indicator}?downloadformat=csv`.
- `--sample N` keeps the first N country rows in interim outputs while the raw ZIP and extracted CSV remain complete.
- The 1906 Games are marked `intercalated`; 1916, 1940, and 1944 are marked `cancelled`.

## R2 (API & integration)

- `api.retries` is interpreted as the maximum number of attempts; backoff is `backoff_factor * 2^(attempt-2)`.
- REST Countries v5 uses bearer authentication, `response_fields`, and offset pagination. The API key is read from the configured environment variable and never written to project files.
- Sample runs write `*_sample` files / `sample/` subfolders and never replace production outputs.
- `country_code` in medals is joined to REST Countries `cca3`; the Games-to-`held_year` lookup comes from `games_index.csv`.
- An invalid or missing saved REST Countries snapshot stops offline execution before downstream stages can publish success-shaped outputs.

## R4 (Cleaning and mapping)

- Host status is based only on the source `*` marker; daggers and other decorative symbols are not host indicators.
- Numeric `rank_clean` values are preserved. Blank source ranks inherit the last numeric rank as a tie; non-numeric entries such as `–` remain missing and do not replace the previous numeric value.
- United Arab Republic (`RAU`, 1960) maps to Egypt (`EGY`) with type `historical_to_current` for the case study. This explicit decision is stored in `config.yaml`.

## R5 (Ranking)

- The minimum population is read from `thresholds.min_population_for_ranking`; missing population values are excluded from the ranking.
## R5

- Rankings are per Games year and sum all teams with the same country code before calculating rates.
- Countries with population below 1,000,000 are omitted so very small populations do not dominate the per-million ranking.
- 59 medal rows without a country code are excluded and logged; missing and non-positive denominators produce NaN ratios.
- Rates use `total_calc`; historical Games use the `held_year` indicator match.
