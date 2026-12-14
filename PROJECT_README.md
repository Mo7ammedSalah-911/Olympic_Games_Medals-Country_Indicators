# Olympic Games Medals and Country Indicators

This is the whole project in one folder: the pipeline and its data, the HTML dashboard, the landing page,
the Power BI report, the screenshots, and the documents.

| Where | What |
|---|---|
| `src/`, `tests/`, `config.yaml`, `requirements.txt` | The pipeline. One command: `python -m src.pipeline` (or double-click `run.bat` on Windows) |
| `data/raw`, `data/interim`, `data/rejected`, `data/final` | The four data layers. `data/final` is what every dashboard reads |
| `landing/` | The animated landing page: open `landing/index.html` |
| `dashboard/` | The six-page HTML dashboard: open `dashboard/index.html` |
| `powerbi/` | The Power BI report and its own `OPEN_ME.md`. Open `powerbi/Olympic_Games_Dashboard.pbit` |
| `screenshots/` | Every page as a PNG, plus the GIFs |
| `docs/` | The audit against the course pack, the defense pack, and the fix report |
| `README.md` | The course README: question, sources, how to run, row counts, cleaning decisions, figures, limitations, team roles |

**How to use this zip.** Unzip it, then paste the folder's contents over your existing project folder. Every
file here replaces its old copy, nothing else is touched.

**There is no `.git` folder inside the zip, on purpose.** Pasting over your own folder leaves your git history
exactly as it is, and shipping a copy of `.git` would have replaced it with mine. If you are starting from an
empty folder instead, run `git init` once and commit in stages - the audit explains why that matters.

A six-page dashboard on 130 years of Summer Olympic medal tables, built from the cleaned dataset in
`data/final` of the Olympic Games Medals & Country Indicators project. One landing page, one interactive
dashboard, one Power BI report, screenshots of every page, and a folder-by-folder README.

![The landing page](screenshots/gifs/landing-hero.gif)

---

## What is in this package

| Folder | What it is | Open it with |
|---|---|---|
| `landing/` | Animated front page for the project, hand-written HTML/CSS/JS, no libraries, no CDN | double-click `landing/index.html` |
| `dashboard/` | The six-page interactive dashboard, hand-written HTML/SVG/JS, reads only the final data | double-click `dashboard/index.html` |
| `powerbi/` | The Power BI report: `.pbit` template, model source, M queries, DAX measures | Power BI Desktop |
| `screenshots/` | One PNG of every dashboard page, the landing page, and animated GIFs of the motion | any image viewer |
| `audit/` | The repo and project checked line by line against the course pack, with the gaps and the fixes | Markdown |
| `docs/` | `DEFENSE_PACK.md` (the two pages to read before the defense) and `FIX_REPORT.md` (every change made to the pipeline, with the run that proved it) | — |

Everything on every page comes from four files: `medals_by_games_team.csv`, `efficiency_ranking.csv`,
`egypt_case_study.csv` and `data_dictionary.csv`. No number is typed by hand, and no missing value is
filled in.

---

## The headline numbers

| | |
|---|---|
| Summer Games in the record | **30** (Athens 1896 → Paris 2024) |
| Rows in the final table | **1,431** (one per team per Games) |
| Medals awarded | **17,915** — 5,819 gold, 5,789 silver, 6,307 bronze |
| Teams on the medal tables | **166**, of which **140** map to a current country |
| Rows with a population figure | **1,044** (World Bank coverage starts in 1960) |
| Egypt's medals | **41** across **12** Games, best Games Tokyo 2020 with 6 |
| Validation checks passing | **10 / 10**, re-run on the final table |

---

## The six pages

Each page answers one question. The screenshot below each heading is the real page, captured from the
running dashboard at 1600 px wide; the GIFs are the same pages moving.

### Page 01 — Overview: every medal, every Games

![Overview](screenshots/page-overview.png)

![Overview page in motion](screenshots/gifs/page-overview.gif)

**Question it answers.** How big is the Olympic medal record, and how did it grow from 122 medals in
Athens to 1,044 in Paris?

**What is on it**

- Five KPI cards: medals awarded (17,915), gold (5,819), teams (166), medals per Games (597), rows in the
  final table (1,431) — each with a 12-Games sparkline.
- Stacked column chart, medals by Games 1896–2024, split gold / silver / bronze, with the host nation in
  the tooltip.
- Horizontal bars: medals by region (Europe 8,759 · Americas 3,989 · Asia 2,440 · Oceania 757 · Africa 481).
- Horizontal bars: the all-time top eight teams (United States 2,783 → Australia 594).
- Table: the last eight Games with host, teams, medals and the host's haul.
- Two insight strips: the 8.6× growth in medals awarded between 1896 and 2024, and Europe's 49% share.

**Measures used:** `Total Medals`, `Medal Gold`, `Medal Silver`, `Medal Bronze`, `Teams`, `Medals per Games`.

---

### Page 02 — Nations: who wins, and for how long

![Nations](screenshots/page-nations.png)

![Nations page in motion: the six-team line drawn left to right, then the region filter redrawing the leaderboard](screenshots/gifs/page-nations.gif)

**Question it answers.** Which teams own the record, how long did their runs last, and what does their
medal mix say about how they win?

**What is on it**

- Four KPI cards: most decorated team (2,783), most Games attended (30), top-three share (27%), teams (166).
- Multi-line chart: medals per Games for the six most decorated teams across all 30 Games, zeros included.
- Leaderboard table with a region filter (All / Europe / Americas / Asia / Oceania / Africa), rank, gold,
  silver, bronze and total.
- Medal-mix panel: gold / silver / bronze as a share of each of the top twelve teams' totals.

**Measures used:** `Total Medals`, `Medal Gold`, `Gold Share %`, `Teams`, `Games`.

---

### Page 03 — Efficiency: medals per person, medals per dollar

![Efficiency](screenshots/page-efficiency.png)

![Efficiency page in motion: the scatter fading in, then the Games-year selector redrawing the rankings for 1988](screenshots/gifs/page-efficiency.gif)

**Question it answers.** Which countries win more than their population and wealth would suggest, and
what happens when the denominator changes?

**What is on it**

- A Games-year selector (1960 → 2024) that redraws the page for the chosen Games.
- Log-log scatter: medals against GDP, bubble size by population, for every country with both figures.
- Top fifteen by medals per million people (New Zealand 3.78 in 2024, Jamaica 2.11, Hungary 1.99).
- Top fifteen by medals per billion dollars of GDP (Kyrgyzstan 0.33, Jamaica 0.27).
- A written panel explaining the population floor, the Games-year denominators, and what a rank does not say.

**Measures used:** `Medals per Million`, `Medals per Billion GDP`, `Countries Ranked`,
`Best Medals per Million`, `Indicator Coverage %`.

---

### Page 04 — Egypt: Games by Games

![Egypt](screenshots/page-egypt.png)

![Egypt page in motion: counters running and the Games-by-Games columns growing](screenshots/gifs/page-egypt.gif)

**Question it answers.** What does Egypt's Olympic record look like across a century, and how does it read
per million people?

**What is on it**

- Five KPI cards: 41 medals, 12 Games with a medal, best Games (6 in 2020), medals per million in 2024
  (0.026, rank 80), and 96 years between the first and latest medal.
- Stacked column chart of Egypt's medals at every Summer Games, with the empty Games visible.
- Dual-axis area chart: population and GDP in the year of each Games (1960 onwards).
- Line chart of medals per million Egyptians, which falls as the population grows faster than the medal count.
- Africa in Paris 2024: every African medal winner, Egypt highlighted.

**Measures used:** `Egypt Medals`, `Egypt Population`, `Egypt GDP`, `Egypt Medals per Million`.

**The 1960 decision.** Egypt's 1960 row is *United Arab Republic*. The reviewed mapping table sends RAU to
EGY as `historical_to_current`; without that decision Egypt loses a Games and a medal.

---

### Page 05 — Hosts: the advantage of hosting

![Hosts](screenshots/page-hosts.png)

![Hosts page in motion: the host columns and the host-bump bars extending](screenshots/gifs/page-hosts.gif)

**Question it answers.** Do hosts win more than they otherwise would, and by how much?

**What is on it**

- Four KPI cards: average host haul (67.9), host share of all medals (11.4%), Games with a host row (30),
  largest host uplift (United States 1904: 248 medals against a usual 86).
- Column chart: medals won by the host nation at each of the 30 Games.
- Bars: the best hosts by medals won while hosting (United States 833, Great Britain 238, France 214).
- Bars: the host bump, host medals minus that team's average in Games it did not host.
- Table: the ten most recent hosts with medals, rank and share of that year's medals.

**Measures used:** `Host Medals`, `Host Share %`, `Total Medals`, `Medals per Games`.

---

### Page 06 — Data quality: what the data can and cannot say

![Data quality](screenshots/page-quality.png)

![Data quality page in motion: the coverage columns and the missing-value bars building](screenshots/gifs/page-quality.gif)

**Question it answers.** Where are the holes in the record, how were they handled, and which checks prove
the table is sound?

**What is on it**

- Five KPI cards: 1,431 rows, 73% indicator coverage, 66 rows with no current country, 10/10 checks passing,
  13 Games with no indicator data at all.
- Stacked columns: rows per Games, split into rows with a population figure and rows without — the reason
  every per-capita chart starts in 1960.
- Bars: missing values by column (GDP 30.2%, population 27.0%, rank_raw 26.1%).
- Mapping-type cards (same 1,351 · no current country 66 · successor 13 · historical to current 1) and the
  table of historical teams kept as their own entity (Soviet Union 1,010 medals, Czechoslovakia 146,
  Unified Team 112 …).
- The ten validation checks, each with PASS and its detail, recomputed from the final table.

**Measures used:** `Rows in Final Table`, `Indicator Coverage %`, `Unmapped Rows`, `Checks Passed`.

---

## Motion, and what moves

![Overview page in motion](screenshots/gifs/page-overview.gif)

| Where | What moves |
|---|---|
| Landing page | Olympic rings drawn stroke by stroke, drifting medal dust on a canvas, floating stat cards, scroll-revealed sections, counters that count up, hover lifts |
| Dashboard pages | Page transition on every navigation, staggered bar growth, lines drawn left to right, dots fading in, numbers counting up, tooltips that follow the cursor |
| Filters | The region filter on Nations and the Games-year selector on Efficiency redraw their charts and tables on the spot |
| Page navigation | Left rail with six numbered icons, arrow keys, page hash links, previous / next buttons in the footer |

Every page has its own GIF in `screenshots/gifs/`, captured from the running page: the five below the
screenshots plus `landing-hero.gif` for the front door.

---

## Opening the Power BI report

1. Open `powerbi/Olympic_Games_Dashboard.pbit` in Power BI Desktop. That file carries its data inside,
   so it needs no parameter and no refresh by hand. `powerbi/Olympic_Games_Dashboard_live.pbit` is the same
   report reading `data/final` through the `ProjectFolder` parameter, for showing the pipeline connection.
2. Power BI asks for the **ProjectFolder** parameter. Point it at the folder that contains your
   `data` and `powerbi` folders, for example `C:\Users\you\Olympic_Games_Medals-Country_Indicators`.
   If the prompt does not appear: **Home → Transform data → Edit parameters**.
3. Click **Refresh**. The model loads from `data/final/*.csv`.
4. **File → Save as → .pbix** — that is the file to submit.

The report has six pages, a star schema of seven tables, twenty-four DAX measures, five relationships and
a page navigator on every page. `powerbi/README.md` documents each page, each measure and each table.

---

## How the data was built

![The team's pipeline animation](screenshots/gifs/olympic-pipeline.gif)

The team's own pipeline animation (`Documents/olympic_pipelineFV.gif` in the repository, reproduced here
unmodified). It walks the three sources, the six processing stages and the Power BI output, and ends on the
numbers the finished run reports: **3 sources, 6 pipeline stages, 10 validation checks, 6 final figures**.

What it shows, in order:

| Stage | What happens |
|---|---|
| Sources | World Bank population and GDP, REST Countries for codes and regions, Wikipedia medal tables for all 30 Summer Games |
| Clean | Host markers and footnotes removed, rejected rows written with a reason, missing values left missing |
| Transform | World Bank wide files reshaped to country-year rows, held year assigned, all Games stacked |
| Integrate | Checked merges on country code and year: 1,365 medal rows matched a country, 66 kept unmapped, 1,044 got an indicator |
| Analysis | Medals per million and per billion dollars, ranked, for the 17 Games with indicators |
| Validate | Ten checks, all passing, re-run on the final table |
| Publish | The four files in `data/final` and the six figures |

Everything on the six dashboard pages comes out of that pipeline, which is why every page can be traced
back to a row.

## Data provenance

| Final file | Rows | Used for |
|---|---|---|
| `medals_by_games_team.csv` | 1,431 | every medal, team, region, host and indicator number |
| `efficiency_ranking.csv` | 1,003 | the published medals-per-million and per-GDP ranking |
| `egypt_case_study.csv` | 12 | the Egypt page's Games-by-Games rows |
| `data_dictionary.csv` | 20 | column names, types and allowed values |

`dashboard/data/build_dashboard_data.py` reads those four files and writes
`dashboard/data/dashboard_data.json` (and the `.js` twin the pages load). Run it again after any data
change and every page follows. The Power BI model reads the same files directly.

---

## Repo audit

`audit/AUDIT_vs_course_pack.md` checks the repository against the course pack requirement by requirement:
the folder skeleton, the six named reports, the six figures, the manifest and its hashes, the README
sections, the row reconciliation and the ten validation checks. It lists what was missing, what was fixed
in `repo_fixes/`, and what only the team can fix (their names, their git history).

---

## Limitations, stated plainly

- Population and GDP come from the World Bank and start in 1960. The 13 earlier Games appear in medal
  charts only.
- Teams with no current country (Soviet Union, Unified Team, East Germany, Czechoslovakia …) are never
  guessed into a modern country. They keep their own row and are excluded from country-level rankings.
- Tokyo's Games are labelled 2020 and were held in 2021; both years exist in the data for that reason.
- The 2024 Wikipedia table parsed 92 rows while its own totals row says 91 NOCs. The parsed rows are kept
  and the discrepancy is documented rather than "fixed" silently.
- The Power BI report shows the same six pages as the HTML dashboard, with the same measures, and carries
  the project's own theme, page art and navigation buttons rather than Power BI's default styling. Motion is
  the HTML dashboard's job; inside Power BI the only true animation is the Play Axis custom visual, and
  `powerbi/README.md` gives the three steps to add it.
