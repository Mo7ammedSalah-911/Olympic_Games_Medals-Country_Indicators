# dashboard/data/

Two generated files plus the generator, and a copy of the project's final dataset.

| Path | What it is |
|---|---|
| `build_dashboard_data.py` | Reads the four CSVs in `final/` and writes the two data files below. Pure pandas, no other dependency |
| `dashboard_data.json` | Every aggregate the dashboard draws: 196 KB, 30 Games, 166 teams, 1,431 rows worth of counts |
| `dashboard_data.js` | The same JSON as `window.OLYMPIC_DATA = {...}` so the pages load from `file://` without a server |
| `final/` | Unmodified copy of the project's `data/final` folder |

## What the JSON contains

`meta` (counts and coverage), `overview` (medals by Games, top nations, region split), `nations`
(full leaderboard, six-team trend, medal mix), `efficiency` (per-Games scatter points and both top-fifteens
for 17 Games), `egypt` (30 Games with medals, population, GDP, per-million and rank), `hosts` (30 host
Games, best hosts, host uplift, summary), `quality` (missing values, coverage by Games, mapping types,
unmapped teams, ten checks, the data dictionary).

## Rules the generator follows

- Reads only `final/*.csv`. Nothing is fetched, nothing is typed in.
- Missing population or GDP stays `null`; it is never turned into zero.
- Country-level aggregates use rows with a `country_code`; team-level aggregates use `team_clean`, so
  historical teams stay separate.
- Ratios are computed from the same denominators the pipeline used (the Games' held year).
