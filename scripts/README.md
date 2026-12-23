<p align="center"><img src="../assets/readme/f-scripts.gif" width="100%" alt="scripts/ · Helper Tools"></p>

<p align="center"><a href="../README.md">🏠 Project home</a></p>

Stand-alone scripts that verify or regenerate parts of the project.

<h2><img src="../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

| File or folder | What it holds |
|---|---|
| `check_final_data.py` | Checks the final table and writes a short report. |
| `verify_project7.py` | Audits the project requirements. |
| `fresh_copy_test.py` | Runs a clean offline copy and compares it with the README contract. |
| `fill_readme.py` | Refreshes the generated blocks in the root README. |
| `build_figures_gallery.py` | Builds `reports/figures_gallery.html`. |
| `generate_visualization_notes.py` | Regenerates the figure findings. |
| `generate_defense_answers.py` | Builds `reports/defense_answers.md`. |
| `trace_rows.py` | Traces random final rows back to their raw records. |

<h2><img src="../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Run from the repository root.

<h2><img src="../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

```bash
python scripts/fill_readme.py
python scripts/fresh_copy_test.py
```
