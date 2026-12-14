# dashboard/

The six-page interactive dashboard. Open `index.html` in any modern browser — no server, no build step,
no internet connection needed.

## Files

| File | What it is |
|---|---|
| `index.html` | The shell: left rail, top bar, page header, footer, and the four scripts |
| `assets/js/charts.js` | A small SVG chart library written for this project: horizontal bars, stacked columns, multi-line, dual-axis area, log-log scatter, sparklines, 100% share bars, tooltips, counters |
| `assets/js/pages.js` | The six page definitions — every panel, card, table and insight strip, with its numbers |
| `assets/js/app.js` | Shell, routing (hash + `?page=`), reveal observer, keyboard navigation, resize re-render |
| `assets/css/app.css` | The design system: palette, panels, KPI cards, tables, legends, animations |
| `assets/fonts/` | Sora and Inter, local WOFF2 |
| `data/dashboard_data.json` | Every number the pages draw, generated from `data/final` |
| `data/dashboard_data.js` | The same JSON wrapped in `window.OLYMPIC_DATA` so the pages work from `file://` |
| `data/build_dashboard_data.py` | The generator: reads the four final CSVs and writes both files |
| `data/final/` | An unmodified copy of the project's final dataset (see `data/final/README.md`) |

## Pages

| # | Page | The question it answers |
|---|---|---|
| 01 | Overview | How big is the record, and how did it grow? |
| 02 | Nations | Who wins, for how long, and with what medal mix? |
| 03 | Efficiency | Who beats their own size, per person and per dollar? |
| 04 | Egypt | What does Egypt's century look like? |
| 05 | Hosts | Do hosts win more than they otherwise would? |
| 06 | Data quality | Where are the holes, and which checks prove the table? |

## Interaction

- Left rail, `←` / `→` keys, the footer pager and URL hashes (`#egypt`) all navigate.
- Page 02: region filter on the leaderboard.
- Page 03: a Games-year selector (1960–2024) redraws the scatter and both rankings.
- Every chart has hover tooltips with the exact figures behind the mark.
- Charts re-render on resize, so the layout holds from 1280 px up.

## Regenerating the data

```bash
cd dashboard
python3 data/build_dashboard_data.py
```

It prints the row, team, country and medal counts it found, and rewrites both data files. Nothing else
in the folder needs touching.

## Screenshot mode

`?shot=1` disables transitions and sets every chart to its final state; `?page=quality` picks the page.
`screenshots/page-*.png` were captured at 1600 px wide, 2× pixel density, with those two parameters.
