<p align="center"><img src="../../assets/readme/f-streamlit_app-pages.gif" width="100%" alt="pages/ · Dashboard Pages"></p>

[🏠 Project home](../../README.md) · [⬆ Up: streamlit_app/](../README.md)

Each file is one page of the app. All of them share the sidebar filters through Session State.

<h2><img src="../../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

| File or folder | What it holds |
|---|---|
| `1_overview.py` | KPI cards, medals per Games, top countries and world map. |
| `2_egypt.py` | Egypt: medals per Games, medal mix, timeline, population and GDP. |
| `3_wealth.py` | Medals against GDP, medals per million, over and under performers. |
| `4_compare.py` | Two to five countries over time, raw and per million. |
| `5_explore.py` | Animated bar race, one-Games ranking and host effect. |
| `6_quality.py` | Missing values, aggregate removal, merges, reconciliation and checks. |
| `7_explorer.py` | Searchable table, data dictionary and CSV download. |

<h2><img src="../../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Registered in `../app.py`. They load through `../data.py` and draw with `../components/`.

<h2><img src="../../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

To add a page, create a file here and add an `st.Page(...)` entry in `app.py`.
