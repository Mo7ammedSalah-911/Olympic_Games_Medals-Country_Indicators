# Integration Report

Generated automatically from the merge log; no numbers are typed by hand.

## Merge summary

| Merge | Keys | Expected | Left rows | Right rows | Matched | Left-only | Right-only | Rows before | Rows after |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| medals_stacked_x_countries_api | country_code | many_to_one | 1431 | 250 | 1365 | 66 | 110 | 1431 | 1431 |
| medals_countries_x_indicators_long | country_code, held_year | many_to_one | 1431 | 14388 | 1044 | 387 | 13348 | 1431 | 1431 |

## Unmatched country information

66 medal rows have no REST Countries metadata (missing country_code, or a code absent from the API):

| country_code | team_original | mapping_type | rows |
|---|---|---|---|
|  | Czechoslovakia | no_current_country | 16 |
|  | Yugoslavia | no_current_country | 14 |
|  | Soviet Union | no_current_country | 9 |
|  | Bahrain | no_current_country | 4 |
|  | Mixed team | no_current_country | 3 |
|  | FR Yugoslavia | no_current_country | 2 |
|  | Russian Empire | no_current_country | 2 |
|  | Bohemia | no_current_country | 2 |
|  | Australasia | no_current_country | 2 |
|  | Ceylon | no_current_country | 1 |
|  | British West Indies | no_current_country | 1 |
|  | Independent Olympic Athletes | no_current_country | 1 |
|  | Formosa | no_current_country | 1 |
|  | Netherlands Antilles | no_current_country | 1 |
|  | Individual Neutral Athletes | no_current_country | 1 |
|  | Independent Olympic Participants | no_current_country | 1 |
|  | ROC | no_current_country | 1 |
|  | Serbia and Montenegro | no_current_country | 1 |
|  | Refugee Olympic Team | no_current_country | 1 |
|  | Taiwan | no_current_country | 1 |
|  | Unified Team | no_current_country | 1 |

## Integration decisions

- Both merges are left merges through `merge_checked()`; every medal row is preserved.
- Medals join countries on `country_code` = REST Countries `cca3` (many-to-one).
- Indicators join on `country_code` and `held_year` = World Bank `year` (many-to-one). `held_year` is used instead of `games_year` because Tokyo 2020 was held in 2021.
- Rows with a missing key never match; missing metadata and indicators stay NaN.
- Left-only rows in the indicator merge mean no World Bank value for that country/year (e.g. historical teams, years before 1960).
- No country mappings are guessed; teams without a current country are listed in `reports/teams_without_country.csv`.
