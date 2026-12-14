# powerbi/

The Power BI version of the dashboard: one `.pbit` template, plus the source it was built from.

## Open it

1. Open `Olympic_Games_Dashboard.pbit` in Power BI Desktop.
2. When it asks for **ProjectFolder**, give it the folder that holds your `data` and `powerbi` folders,
   for example `C:\Users\you\Olympic_Games_Medals-Country_Indicators`.
   No prompt? **Home → Transform data → Edit parameters**.
3. **Refresh**. The model loads from `data/final/*.csv` and `powerbi/model/quality_checks.csv`.
4. **File → Save as → .pbix**. That `.pbix` is the file to submit.

A `.pbit` is a template: it carries the model, the measures, the relationships and the report pages, but
not the data. Power BI asks for the one parameter it needs and refreshes once. Nothing else to configure.

## What is inside

| | |
|---|---|
| Pages | 6, in order: Overview, Nations, Efficiency, Egypt, Hosts, Data quality |
| Tables | 7 — 2 fact tables, 4 dimensions, 1 check table |
| Relationships | 5 |
| Measures | 24 |
| Visuals | 91 (12–16 per page: KPI cards, two charts, a table, footer and navigation) |
| Canvas | 1280 × 720, ink canvas with the project's own theme and page art |

## The look

The report is not left on Power BI's default styling. It carries the project's own theme and art:

| Piece | What it is |
|---|---|
| `StaticResources/RegisteredResources/OlympicTheme-6f2c41a8.json` | The theme: ink canvas `#0B1220`, card fill `#111A2E`, hairline border `#22304A`, the gold / silver / bronze palette `#F6C445 / #C6D2E4 / #CF8A57`, one type ramp (Segoe UI Semibold headings, Segoe UI labels), styling for cards, tables, axes, legends and tooltips, and Power BI's default visual titles and hover headers switched off |
| `StaticResources/RegisteredResources/olympic_bg.png` | 1280 × 720 page art: ink gradient, a warm gold glow top right, a gold hairline under the header band, a rule above the footer |
| Every page | Eyebrow label, headline and one-line subtitle; a four-card KPI row on the same grid; two charts; one table; a provenance footer and "n / 6" |
| Every page | A page navigator in the header and `‹ Prev` / `Next ›` buttons in the footer, wired to the other pages |

### Tables

| Table | Source | Columns | Column list |
|---|---|---|---|
| `FactMedals` | `data/final/medals_by_games_team.csv` | 11 | games_year, team_clean, gold, silver, bronze, total_calc, rank_clean, host_flag, indicator_available, population, gdp_usd |
| `DimTeam` | same file, shaped in M | 6 | team_clean, country_code, mapping_type, name_common, region, subregion |
| `DimGames` | same file, grouped in M | 5 | games_year, held_year, host_team, teams, medals |
| `DimCountry` | same file, distinct in M | 4 | country_code, name_common, region, subregion |
| `FactEfficiency` | `data/final/efficiency_ranking.csv` | 7 | country_code, name_common, games_year, total_calc, medals_per_million, medals_per_billion_gdp, rank |
| `MissingByColumn` | same medals file, `Table.Profile` in M | 3 | column_name, missing, pct |
| `QualityChecks` | `powerbi/model/quality_checks.csv` | 4 | check_name, result, detail, passed |

Only `QualityChecks` comes from a derived file. It is generated from `data/final` by
`model/build_quality_checks.py` and holds the ten validation checks recomputed on the final table —
no new data, no typed-in numbers.

### Relationships

```
FactMedals[team_clean]  →  DimTeam[team_clean]
FactMedals[games_year]  →  DimGames[games_year]
FactEfficiency[games_year] → DimGames[games_year]
FactEfficiency[country_code] → DimCountry[country_code]
DimTeam[country_code] → DimCountry[country_code]
```

`MissingByColumn` and `QualityChecks` are intentionally disconnected: they are report furniture, not
slices of the fact table.

### Measures

All 24 are in `measures.dax`, grouped by home table:

`Total Medals`, `Medal Gold`, `Medal Silver`, `Medal Bronze`, `Rows in Final Table`, `Teams`, `Games`, `Medals per Games`,
`Host Medals`, `Host Share %`, `Gold Share %`, `Indicator Coverage %`, `Medals per Million`,
`Medals per Billion GDP`, `Egypt Medals`, `Egypt Population`, `Egypt GDP`, `Egypt Medals per Million`,
`Unmapped Rows`, `Rank by Medals`, `Countries Ranked`, `Checks Passed`, `Best Medals per Million`,
`Missing Values`.

`Medals per Million` is a ratio of sums (total medals ÷ total population × 1,000,000), not an average of
row-level ratios. For a single country in a single Games the two are identical; across Games the ratio of
sums is the honest aggregate, and the page says so.

### Pages

| Page | Visuals |
|---|---|
| 01 Overview | 4 cards, stacked columns of medals by Games (gold / silver / bronze), bars of the all-time top teams, a table of the most recent Games, a reading note |
| 02 Nations | 4 cards, bars of all-time totals, bars of gold share, a leaderboard table with region and Games attended |
| 03 Efficiency | 4 cards, scatter of medals against medals per million, bars of medals per billion dollars, the published efficiency ranking table |
| 04 Egypt | 4 cards, columns of Egypt's medals by Games, a line of population and GDP, a Games-by-Games table with the per-million figure |
| 05 Hosts | 4 cards, columns of host medals by Games, bars of medals won while hosting, a table of hosts with their share |
| 06 Data quality | 4 cards, bars of missing values by column, the ten-check table, the historical-teams table |

## Motion: what Power BI actually does

Straight answer, because it matters for what you can promise in a defense:

**In the report**
- A **page navigator** on every page: one click between the six pages.
- **`‹ Prev` / `Next ›` buttons** in every footer, wired with the documented `PageNavigation` action.
- Cross-filtering and highlighting: click a bar on Overview and the rest of the page responds.
- Hover tooltips with the exact figures.
- Any slicer or filter redraws the visuals; that is the report's "animation".

One caveat, stated plainly: the theme, the page art and the button wiring are inside the `.pbit` and were
verified by unpacking it (6 pages, 91 visuals, 12 buttons with `PageNavigation` links, the theme registered
as the report's custom theme). Nobody has seen it rendered: Power BI Desktop does not run in this
environment, so the first real look is his, on Windows.

**Optional, one minute of work**
- An **animated scatter** (the Play axis effect) needs the free **Play Axis** custom visual from
  AppSource: *Get more visuals → search "Play Axis" → Add*, then put `DimGames[games_year]` on its
  field and press play on page 03. Power BI Desktop does not ship a play axis of its own.

**Not possible in Power BI, and not faked here**
- Page transition animations, CSS-style motion, a landing animation, or anything that moves on its own
  when the report opens. Power BI report pages are static until you interact with them.
- That motion lives in the HTML landing page and the HTML dashboard in this package, which is why both
  are shipped alongside the `.pbit` and why the GIFs in `screenshots/gifs/` come from those.

## Source files

| Path | What it is |
|---|---|
| `Olympic_Games_Dashboard.pbit` | The compiled template |
| `model/author_pbit.py` | The generator that writes the whole PbixProj source: tables, columns, measures, relationships, pages, visuals |
| `model/Olympic_Dashboard_PBI/` | The generated PbixProj source that was compiled |
| `model/quality_checks.csv` | The ten checks, generated from `data/final` |
| `model/build_quality_checks.py` | The script that writes that CSV |
| `queries/*.m` | The seven Power Query expressions, one per table, for reading or re-using by hand |
| `measures.dax` | All 24 measures with their format strings |

Rebuild after changing a page or a measure:

```bash
cd powerbi/model
python3 author_pbit.py
pbi-tools.core compile Olympic_Dashboard_PBI ../Olympic_Games_Dashboard.pbit PBIT true
```

`pbi-tools` Core is the cross-platform build; it compiles the source into a `.pbit` without Power BI
Desktop. If you edit the report inside Desktop instead, save as `.pbix` and skip this step entirely.
