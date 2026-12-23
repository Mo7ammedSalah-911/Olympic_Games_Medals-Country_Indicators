<p align="center"><img src="../../../assets/readme/f-dashboard-assets-js.gif" width="100%" alt="js/ · Dashboard Scripts"></p>

[🏠 Project home](../../../README.md) · [⬆ Up: dashboard/assets/](../README.md)

Plain JavaScript with hand-written SVG charts.

<h2><img src="../../../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

| File or folder | What it holds |
|---|---|
| `charts.js` | Chart primitives and tooltips. Loaded first. |
| `pages.js` | The six page definitions. |
| `app.js` | Shell, routing and keyboard navigation. |

<h2><img src="../../../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Reads `window.OLYMPIC_DATA` from `../../data/dashboard_data.js`.

<h2><img src="../../../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

Keep the load order: charts, pages, app.
