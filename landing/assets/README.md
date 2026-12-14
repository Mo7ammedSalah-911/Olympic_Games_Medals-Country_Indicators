# landing/assets/

| Folder | What is in it |
|---|---|
| `css/landing.css` | The single stylesheet: palette, nav, hero, sections, cards, pipeline, band, footer, and every keyframe used by the page |
| `js/landing.js` | Canvas dust, scroll reveals, counters, the six page cards built from the data file |
| `fonts/` | Sora (400/600/700/800) and Inter (400/500/600/700) as WOFF2, loaded from the local filesystem so the page needs no internet |

No framework, no build step, no CDN. Editing the CSS is enough to restyle the page; the JavaScript only adds
motion and fills in numbers from `../../dashboard/data/dashboard_data.js`.
