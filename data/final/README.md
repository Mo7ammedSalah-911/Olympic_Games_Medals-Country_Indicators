<p align="center"><img src="../../assets/readme/f-data-final.gif" width="100%" alt="data/final/ · Published Dataset"></p>

[🏠 Project home](../../README.md) · [⬆ Up: data/](../README.md)

The checked output of the pipeline.

<h2><img src="../../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

| File or folder | What it holds |
|---|---|
| `medals_by_games_team.csv` | 1,431 rows, 20 columns: one row per team per Games with medals, rank, codes, region, population and GDP. |
| `efficiency_ranking.csv` | 1,007 rows: medals per million people and per billion US$ of GDP, ranked per Games. |
| `egypt_case_study.csv` | 12 rows: Egypt, including 1960 as the United Arab Republic. |
| `data_dictionary.csv` | 26 rows: name, type, description, source, example and allowed values. |

<h2><img src="../../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Written by the integrate and analysis stages; read by `streamlit_app/`, the figures and the tests.

<h2><img src="../../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

Missing population or GDP is left empty on purpose. Do not fill it with zero.
