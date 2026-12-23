"""Shared fixtures for the dashboard tests.

The dashboard tests need Streamlit, so they are skipped as a group when it is
not installed; the project's pipeline suite keeps running without it.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = APP_DIR.parent
for path in (APP_DIR, REPO_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

try:  # pragma: no cover - only exercised when Streamlit is missing
    import streamlit  # noqa: F401
except ImportError:  # pragma: no cover
    collect_ignore_glob = ["test_*.py"]


@pytest.fixture(scope="session")
def app_dir() -> Path:
    return APP_DIR


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def medals():
    import data as datalib

    return datalib.load_medals()


@pytest.fixture(scope="session")
def default_filters(medals) -> dict:
    import data as datalib
    from components import filters as filter_bar

    years = filter_bar.game_years(medals)
    return {
        "years": (years[0], years[-1]),
        "regions": [],
        "subregions": [],
        "countries": [],
        "measure": "total_calc",
        "measure_label": "Total medals",
        "include_historical": True,
        "min_population": datalib.default_min_population(),
    }
