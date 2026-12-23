# Olympic medals dashboard (Streamlit)

An animated, dark-themed dashboard for the Olympic Games medals project. It reads the files the
pipeline writes under `data/` and `reports/` and shows nothing that is not in those files: no sample
data, no typed-in numbers, no network calls.

## Run it

```bash
cd streamlit_app
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Then open the address Streamlit prints (usually http://localhost:8501).

Run it from inside `streamlit_app/`: Streamlit reads `.streamlit/config.toml` from the working
directory, and that file holds the dark theme. The app itself finds the repository through its own
path, so it works from any directory, but the theme only applies when the working directory is
`streamlit_app/`.

The app needs the pipeline outputs to exist: `data/final/`, `data/interim/` and `reports/`. Rebuild
them from the repository root with `python -m src.pipeline` if the folder is empty.

## Pages

| Page | What it shows |
|---|---|
| Overview | KPI cards, medals per Games, top countries, world map by country code |
| Egypt case study | Egypt's medals per Games, medal mix, timeline with the 1960 United Arab Republic note, population and GDP context |
| Wealth and population | Medals against GDP (log axes), top 15 medals per million, over/under performers |
| Country comparison | Two to five countries over time, raw and per million |
| Explore the Games | Animated bar race with play/pause, ranking for one Games, host effect |
| Data quality | Missing values before/after cleaning, population before/after aggregate removal, merge outcomes, row-count reconciliation, validation checks, change log |
| Data explorer | Searchable table, data dictionary, CSV download of the filtered rows |

## How the numbers are built

* Medals are summed per country and Games year **before** any division, so East and West Germany are
  one German row in 1968, 1972, 1976 and 1988.
* Population and GDP are counted once per country-year and are never summed across years. Over a range
  of years the app shows per-Games values or a clearly labelled value for one Games.
* Population and GDP start in 1960 and are missing for some teams: charts show a gap and say how many
  rows they leave out, and the tables say "No data" instead of zero.
* Teams with no current country (Soviet Union, Czechoslovakia, Unified Team, ...) stay in medal totals
  and leave the country-level tables, because they have no population or GDP row.
* The 2020 Games were held in 2021; `held_year` carries that and the labels say so.
* `total_calc` is the medal total column.
* The per-capita ranking floor comes from `config.yaml` (`thresholds.min_population_for_ranking`).

## Layout of the code

```
streamlit_app/
├── app.py                  entry point: theme, page routing (st.navigation)
├── data.py                 cached loading + every aggregation rule
├── pages/                  one file per page (7)
├── components/
│   ├── cards.py            KPI cards with count-up numbers
│   ├── charts.py           Plotly builders and the shared dark template
│   ├── filters.py          sidebar filters, stored in Session State
│   └── layout.py           header, findings, notes, empty states, CSS loader
├── assets/
│   ├── style.css           dark theme layer on top of .streamlit/config.toml
│   └── kpi_cards.html      card markup, glow/hover CSS and the count-up script
├── .streamlit/config.toml  theme colours, radius, chart palette
├── requirements.txt        pinned runtime versions
├── requirements-dev.txt    pytest and Playwright for the checks below
└── tests/
```

The look: a fixed background of three soft colour fields, a faint ring field and one large
five-ring motif, drawn in CSS and inline SVG so it needs no network. Page titles are set in an
editorial serif (`Iowan Old Style`/Palatino/Georgia stack) against a UI sans for everything else, with
gold eyebrows and tabular numerals. Charts keep solid cards on top of the background, so decoration
never sits under the data.

The only JavaScript is the KPI count-up, in `assets/kpi_cards.html`. Charts are Plotly; the animated
ones have Play and Pause buttons and never start on their own, so a reader who prefers reduced motion
sees a still chart until they press Play. CSS animation (page fade-in, card hover) is inside
`@media (prefers-reduced-motion: no-preference)` and the count-up script reads
`matchMedia('(prefers-reduced-motion: reduce)')`.

## Checks

```bash
pip install -r requirements-dev.txt
playwright install chromium

pytest tests/                        # unit rules, cross-checks against data/final, AppTest page loads
python tests/visual_check.py --width 1440 --height 900 --out /tmp/shots/desktop
python tests/visual_check.py --width 390 --height 844 --out /tmp/shots/phone
```

`tests/visual_check.py` starts the app on port 8599, walks the sidebar, saves one screenshot per page
and fails if a page raises or the browser console reports an error.

## Known limits

* The world map needs a country code: teams without one are counted in the totals and left off the map,
  and the note under the chart says how many rows that is.
* The over/under performer model is a simple log-linear fit of medals on population and GDP for one
  Games. It is descriptive, not causal, and the page says so.
* The data-quality page reports the whole pipeline output and ignores the sidebar filters; it says so on
  the page.
