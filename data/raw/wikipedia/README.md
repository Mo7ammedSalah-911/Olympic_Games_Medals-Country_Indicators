<p align="center"><img src="../../../assets/readme/f-data-raw-wikipedia.gif" width="100%" alt="wikipedia/ · Cached Pages"></p>

[🏠 Project home](../../../README.md) · [⬆ Up: data/raw/](../README.md)

Cached Wikipedia medal-table pages, so that offline runs make no network request.

<h2><img src="../../../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

| File or folder | What it holds |
|---|---|
| `<year>_medal_table.html` | 30 files: 1896, 1900, 1904, 1908, 1912, 1920, 1924, 1928, 1932, 1936, 1948, 1952, 1956, 1960, 1964, 1968, 1972, 1976, 1980, 1984, 1988, 1992, 1996, 2000, 2004, 2008, 2012, 2016, 2020, 2024. |

<h2><img src="../../../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Fetched by `src/scrape_medals.py` (1 second delay, robots.txt respected) and parsed into `data/interim/medals_parsed/`.

<h2><img src="../../../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

A valid cached page is never downloaded again.
