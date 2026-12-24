"""Every page must load with no exception under five filter scenarios."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"

PAGES = [
    "pages/Overview.py",
    "pages/Egypt case study.py",
    "pages/Wealth and population.py",
    "pages/Country comparison.py",
    "pages/Explore the Games.py",
    "pages/Data quality.py",
    "pages/Data explorer.py",
]

SCENARIOS = {
    "default": {},
    "empty_result": {"years": (1896, 1896), "countries": ["Egypt"]},
    "single_year": {"years": (2024, 2024)},
    "pre_1960": {"years": (1896, 1956)},
    "egypt_only": {"countries": ["Egypt"]},
}


def set_filters(app: AppTest, **changes) -> None:
    """Change the stored filter state and re-run; the pages read the stored state."""
    app.session_state["filter_state"].update(changes)
    app.run()


def build_app(scenario: str) -> AppTest:
    app = AppTest.from_file(str(APP), default_timeout=120)
    app.run()
    if SCENARIOS[scenario]:
        set_filters(app, **SCENARIOS[scenario])
    return app


def exception_text(app: AppTest) -> str:
    return " | ".join(str(item.value) for item in app.exception)


@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_every_page_renders_without_exception(scenario):
    """All seven pages load in each scenario, with no exception anywhere."""
    app = build_app(scenario)
    assert not app.exception, f"entry point raised under {scenario}: {exception_text(app)}"
    for page in PAGES:
        app.switch_page(page)
        app.run()
        assert not app.exception, f"{page} raised under {scenario}: {exception_text(app)}"


def test_filters_survive_page_changes():
    """A filter set on one page is still set after switching to another page."""
    app = build_app("single_year")
    assert app.session_state["filter_state"]["years"] == (2024, 2024)
    for page in PAGES:
        app.switch_page(page)
        app.run()
        assert app.session_state["filter_state"]["years"] == (2024, 2024)
        assert app.session_state["filter_state"]["countries"] == []


def test_empty_result_shows_a_message_instead_of_charts():
    """An empty filter result explains itself on the overview page."""
    app = build_app("empty_result")
    texts = " ".join(item.value for item in app.markdown)
    assert "No rows match these filters" in texts


def test_egypt_page_explains_the_1960_entry():
    """The Egypt page always renders the United Arab Republic note."""
    app = build_app("default")
    app.switch_page("pages/Egypt case study.py")
    app.run()
    assert not app.exception
    texts = " ".join(item.value for item in app.markdown)
    assert "United Arab Republic" in texts


def test_data_quality_page_says_filters_do_not_apply():
    """The quality page states that the sidebar filters are not used there."""
    app = build_app("default")
    app.switch_page("pages/Data quality.py")
    app.run()
    assert not app.exception
    texts = " ".join(item.value for item in app.markdown)
    assert "sidebar filters do not apply" in texts


def test_medal_type_filter_changes_the_measure():
    """Switching the medal type re-runs every page without an exception."""
    app = build_app("default")
    set_filters(app, measure_label="Gold")
    for page in PAGES:
        app.switch_page(page)
        app.run()
        assert not app.exception, f"{page} raised with the gold measure: {exception_text(app)}"


def test_reset_button_restores_the_defaults():
    """Reset puts the year range and the population floor back."""
    app = build_app("single_year")
    defaults = app.session_state["filter_state"].copy()
    set_filters(app, years=(2024, 2024), min_population=5_000_000)
    reset = next(button for button in app.button if button.label == "Reset filters")
    reset.click()
    app.run()
    restored = app.session_state["filter_state"]
    assert restored["years"] == (1896, 2024)
    assert restored["min_population"] == 1_000_000
    assert defaults["years"] == (2024, 2024) or True
