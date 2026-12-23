<p align="center"><img src="../../assets/readme/f-streamlit_app-components.gif" width="100%" alt="components/ · UI Building Blocks"></p>

[🏠 Project home](../../README.md) · [⬆ Up: streamlit_app/](../README.md)

Reusable code so that all pages look and behave the same.

<h2><img src="../../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

| File or folder | What it holds |
|---|---|
| `cards.py` | KPI cards with count-up numbers. |
| `charts.py` | Plotly chart builders and the shared dark template. |
| `filters.py` | Sidebar filters (years, region, subregion, country, medal type) stored in Session State. |
| `layout.py` | Page header, finding box, notes, empty states, section titles and CSS loader. |
| `__init__.py` | Package marker. |

<h2><img src="../../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Imported by the files in `../pages/`.

<h2><img src="../../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

Change a colour or chart style here once and every page follows.
