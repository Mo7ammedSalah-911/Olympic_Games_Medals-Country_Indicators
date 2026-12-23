<p align="center"><img src="../assets/readme/f-data.gif" width="100%" alt="data/ · Data Layers"></p>

<p align="center"><a href="../README.md">🏠 Project home</a></p>

All data the pipeline reads or writes, separated by how much it can be trusted.

<h2><img src="../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

| File or folder | What it holds |
|---|---|
| `raw/` | Untouched downloads plus the hash manifest. [Details](raw/README.md) |
| `reference/` | Hand-kept lookup tables. [Details](reference/README.md) |
| `interim/` | Working files between stages. [Details](interim/README.md) |
| `rejected/` | Every dropped row with its reason. [Details](rejected/README.md) |
| `final/` | The published dataset. [Details](final/README.md) |

<h2><img src="../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Flow: `raw/` → `interim/` → `final/`, with dropped rows going to `rejected/`.

<h2><img src="../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

Do not edit generated files by hand. Re-run the pipeline instead.
