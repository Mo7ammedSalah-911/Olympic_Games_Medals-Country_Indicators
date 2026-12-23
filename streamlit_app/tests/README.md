<p align="center"><img src="../../assets/readme/f-streamlit_app-tests.gif" width="100%" alt="tests/ · Dashboard Tests"></p>

[🏠 Project home](../../README.md) · [⬆ Up: streamlit_app/](../README.md)

Checks for the dashboard only. The pipeline tests live in the root `tests/` folder.

<h2><img src="../../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

| File or folder | What it holds |
|---|---|
| `conftest.py` | Shared fixtures; loads the published tables. |
| `test_aggregation.py` | Aggregation rules. |
| `test_crosscheck.py` | App numbers against `data/final`. |
| `test_pages_apptest.py` | Every page loads without an exception under five filter scenarios. |
| `visual_check.py` | Headless browser walk that screenshots each page and fails on console errors. |

<h2><img src="../../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Protects `streamlit_app/` from drifting away from the pipeline output.

<h2><img src="../../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

```bash
pip install -r streamlit_app/requirements-dev.txt
python -m pytest streamlit_app/tests
```
