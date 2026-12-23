<p align="center"><img src="../assets/readme/f-streamlit_app.gif" width="100%" alt="streamlit_app/ · Dashboard"></p>

<p align="center"><a href="../README.md">🏠 Project home</a></p>

A seven-page dashboard. It reads only the files under `data/` and `reports/`, and needs no network for its data.

<h2><img src="../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

### Root

| File or folder | What it holds |
|---|---|
| `app.py` | Entry point: page config, CSS, sidebar title and `st.navigation`. |
| `data.py` | Cached loaders and every aggregation rule shared by the pages. |
| `requirements.txt` | Pinned runtime packages (Streamlit, Plotly, pandas, ...). |
| `requirements-dev.txt` | Extra test tools: pytest and Playwright. |
| `.streamlit/config.toml` | Theme colours, corner radius and chart palette. |

### Sub-folders

| File or folder | What it holds |
|---|---|
| `pages/` | One file per dashboard page. See [pages/](pages/README.md). |
| `components/` | Reusable cards, charts, filters and layout. See [components/](components/README.md). |
| `assets/` | Stylesheet and KPI card template. See [assets/](assets/README.md). |
| `tests/` | Unit, cross-check and page-load tests. See [tests/](tests/README.md). |

<h2><img src="../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Consumes `data/final/`, `data/interim/`, `reports/` and `config.yaml`. It never writes to them.

<h2><img src="../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

Run from inside this folder, otherwise the theme file is not picked up.

```bash
cd streamlit_app
pip install -r requirements.txt
streamlit run app.py
```

**Rules the app follows:** medals are summed per country and Games before any division; population and GDP are never summed across years; a missing value shows as *No data*, never zero; teams with no current country stay in totals but leave country tables.

**Known limits**

- The world map skips teams without a country code; the note under the chart says how many rows that is.
- The over/under performer model is a simple log-linear fit for one Games. It is descriptive, not causal.
- The data quality page reports the whole dataset and ignores the sidebar filters.
- Animated charts move only after you press Play, and CSS motion respects the reduced-motion setting.

**Screenshot check:** `python tests/visual_check.py --width 1440 --height 900 --out /tmp/shots`

<h2><img src="../assets/readme/h-use.gif" width="100%" alt="Deploying It"></h2>

A host installs one dependency file: the first it finds next to the entry point, otherwise the one in the
repository root. For `streamlit_app/app.py` that is `requirements.txt` here; a host that reads the root file
gets the root `requirements.txt`. Both are kept complete, the root one a superset of this one, because
anything imported at module level (`streamlit`, `plotly`, `pandas`, `numpy`, `PyYAML`, `pyarrow`) must be
installed or the app stops at `ModuleNotFoundError`.

Streamlit reads `.streamlit/config.toml` from the working directory, so the theme exists twice:
`streamlit_app/.streamlit/config.toml` for `streamlit run app.py` from this folder, and
`.streamlit/config.toml` at the repository root for `streamlit run streamlit_app/app.py` from the root, which
is how a host launches it. Keep the two copies identical.
