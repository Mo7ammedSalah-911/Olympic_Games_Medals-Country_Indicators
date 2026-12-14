# dashboard/assets/js/

| File | Responsibility |
|---|---|
| `charts.js` | The SVG chart primitives and the tooltip, counter and sizing helpers. Loaded first |
| `pages.js` | The six page definitions: `pageOverview`, `pageNations`, `pageEfficiency`, `pageEgypt`, `pageHosts`, `pageQuality`, and the `PAGES` manifest |
| `app.js` | The shell: builds the rail, routes on hash or `?page=`, renders the header, observes reveals, handles keys and resize |

Load order matters: `charts.js` defines the palette and helpers that `pages.js` uses, and `app.js` calls
into both.
