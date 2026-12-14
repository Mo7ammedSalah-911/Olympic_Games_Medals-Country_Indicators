# dashboard/assets/

| Folder | What is in it |
|---|---|
| `css/app.css` | The design system: colour tokens, rail, top bar, KPI cards, panels, tables, legends, tooltips, animation keyframes, screenshot mode |
| `js/charts.js` | The chart library: `hbar`, `stackedCol`, `multiLine`, `areaLine`, `scatterLog`, `shareBar`, `spark`, tooltips, counters. Pure SVG, no dependency |
| `js/pages.js` | The six pages as data: every panel, card, table, insight strip and its copy |
| `js/app.js` | Shell, routing, reveal observer, keyboard navigation, resize handling |
| `fonts/` | Sora and Inter, local WOFF2 files |

## Why hand-written charts

The pack's rules for figures (no pie charts, sorted categories, units on axes, no numbers typed by hand)
are easier to keep when the chart code is ours: every mark is a number from `data/dashboard_data.json`, and
each chart function takes its data as an argument. There is no chart library to configure and no CDN to
depend on, which is why the dashboard also works offline from a `file://` URL.
