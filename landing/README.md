# landing/

The animated front page of the project. Open `index.html` in any modern browser (double-click works,
no server needed).

## Files

| File | What it is |
|---|---|
| `index.html` | The page itself: hero, the question, the seven-stage pipeline, the six page cards, the numbers band, the sources, the footer |
| `assets/css/landing.css` | Every style, hand-written. Dark palette shared with the dashboard, plus the hero animation keyframes |
| `assets/js/landing.js` | Drifting medal-dust canvas, scroll reveals, counters, and the six page cards built from the data file |
| `assets/fonts/` | Sora and Inter as local WOFF2 files, so the page renders identically offline |

## What is animated, and how

| Element | Technique |
|---|---|
| Olympic rings | SVG `stroke-dashoffset` draw, staggered 120 ms per ring, then a slow float loop |
| Background dust | Canvas 2D, 70 particles at 60 fps, respects `prefers` nothing else — pure `requestAnimationFrame` |
| Floating stat cards | CSS `cardIn` keyframes with delays, plus a bar that grows from zero and six medals that pop in |
| Section reveals | `IntersectionObserver` adds `.is-in`; CSS handles the transform and delay per element |
| Numbers | `requestAnimationFrame` count-up with an ease-out curve, triggered when the element enters view |
| Page cards | Mini bar charts built from the real data, each bar growing with a staggered delay |

If JavaScript is blocked, the reveal safety net still shows every section after 1.2 s.

## Data

The page loads `../dashboard/data/dashboard_data.js` — the same generated file the dashboard reads — so
the hero numbers, the page-card bars and the numbers band cannot drift from the dashboards.

## Screenshot mode

Add `?shot=1` to the URL to freeze every animation at its end state. That is how `screenshots/landing-hero.png`
and `screenshots/landing-full.png` were captured, and how `screenshots/gifs/landing-hero.gif` was recorded.
