"""Tests for guarded country-level efficiency metrics."""

import pandas as pd

from src.analysis import build_efficiency_ranking, calculate_efficiency_metrics


def test_division_guards_keep_missing_and_zero_denominators_nan() -> None:
    """A zero or absent population/GDP value must not become an infinite or zero ratio."""
    frame = pd.DataFrame([
        {"total_calc": 4, "population": None, "gdp_usd": 0},
        {"total_calc": 5, "population": 0, "gdp_usd": None},
        {"total_calc": 6, "population": 1000000, "gdp_usd": 1000000000},
    ])

    metrics = calculate_efficiency_metrics(frame)

    assert pd.isna(metrics.loc[0, "medals_per_million"])
    assert pd.isna(metrics.loc[0, "medals_per_billion_gdp"])
    assert pd.isna(metrics.loc[1, "medals_per_million"])
    assert pd.isna(metrics.loc[1, "medals_per_billion_gdp"])
    assert metrics.loc[2, "medals_per_million"] == 6
    assert metrics.loc[2, "medals_per_billion_gdp"] == 6


def test_teams_sharing_country_code_are_summed_before_division() -> None:
    """Historical teams sharing DEU must become one country total before calculating rates."""
    final = pd.DataFrame([
        {
            "country_code": "DEU", "name_common": "Germany", "games_year": 1992,
            "total_calc": 10, "population": 80000000, "gdp_usd": 4000000000000,
        },
        {
            "country_code": "DEU", "name_common": "Germany", "games_year": 1992,
            "total_calc": 5, "population": 80000000, "gdp_usd": 4000000000000,
        },
        {
            "country_code": None, "name_common": None, "games_year": 1992,
            "total_calc": 20, "population": None, "gdp_usd": None,
        },
    ])

    ranking, excluded_rows = build_efficiency_ranking(final, min_population=1)

    assert excluded_rows == 1
    assert len(ranking) == 1
    assert ranking.loc[0, "country_code"] == "DEU"
    assert ranking.loc[0, "total_calc"] == 15
    assert ranking.loc[0, "medals_per_million"] == 15 / 80
