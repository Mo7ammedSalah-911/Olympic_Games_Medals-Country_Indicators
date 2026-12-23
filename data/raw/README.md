<p align="center"><img src="../../assets/readme/f-data-raw.gif" width="100%" alt="data/raw/ · Source Files"></p>

[🏠 Project home](../../README.md) · [⬆ Up: data/](../README.md)

Original downloads. `MANIFEST.csv` records URL, UTC retrieval time, SHA-256, size and row count.

<h2><img src="../../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

| File or folder | What it holds |
|---|---|
| `MANIFEST.csv` | Provenance and hashes. |
| `SP.POP.TOTL.zip` · `SP.POP.TOTL/` | World Bank population: archive and extracted CSVs. |
| `NY.GDP.MKTP.CD.zip` · `NY.GDP.MKTP.CD/` | World Bank GDP (current US$): archive and extracted CSVs. |
| `restcountries_v5_all.json` | Country snapshot the pipeline reads. |
| `restcountries_all.json` | Old snapshot that holds a deprecation error, not country data. Not used. |
| `wikipedia/` | 30 cached medal-table pages. [Details](wikipedia/README.md) |

<h2><img src="../../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Written by the ingest and scrape stages in download mode; read by every offline run.

<h2><img src="../../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

Never open and re-save these files: that changes their hash. `.gitattributes` disables line-ending conversion here.
