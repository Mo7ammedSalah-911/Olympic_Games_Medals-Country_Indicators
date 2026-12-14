# dashboard/data/final/

A byte-for-byte copy of `data/final` from the Olympic Games Medals & Country Indicators repository, made
so this package runs on its own. Do not edit these files here; edit them in the repo and copy again.

| File | Rows | Columns | What it holds |
|---|---|---|---|
| `medals_by_games_team.csv` | 1,431 | 20 | One row per team per Summer Games: medals, rank, host flag, held year, mapping type, country code, region, population, GDP |
| `efficiency_ranking.csv` | 1,003 | 7 | Medals per million people and per billion dollars of GDP, ranked, for the 17 Games with indicators |
| `egypt_case_study.csv` | 12 | 8 | Egypt's Games with medals, population and GDP |
| `data_dictionary.csv` | 20 | 6 | Column name, type, description, source, example, allowed values |

Checks that hold on these files, and are re-run inside the dashboard: gold + silver + bronze equals
`total_calc` on every row, no negative medal counts, one row per Games and team, exactly one host per
Games, positive population and GDP wherever they exist, and three-letter country codes.
