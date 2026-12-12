"""Focused tests for reshaping, held-year alignment and stacking."""

import pandas as pd

from src.transform import assign_years, stack_medals, wide_to_long


def test_wide_to_long_keeps_missing_values_and_integer_years() -> None:
    """The long contract should retain absent observations rather than turning them into zero."""
    wide = pd.DataFrame({
        "Country Name": ["Egypt", "France"],
        "Country Code": ["EGY", "FRA"],
        "Indicator Name": ["Population", "Population"],
        "Indicator Code": ["SP.POP.TOTL", "SP.POP.TOTL"],
        "1960": [26000000, None],
        "1961": [27000000, 46000000],
    })

    long = wide_to_long(wide, "population")

    assert long.shape == (4, 3)
    assert long.columns.tolist() == ["country_code", "year", "population"]
    assert long["year"].dtype == "int64"
    assert pd.isna(long.loc[(long["country_code"] == "FRA") & (long["year"] == 1960), "population"]).all()


def test_tokyo_uses_held_year_not_games_year() -> None:
    """A 2020-only indicator must not make a Tokyo 2020 medal row available."""
    medals = pd.DataFrame([{"games_year": 2020, "country_code": "JPN"}])
    games = pd.DataFrame([{"games_year": 2020, "held_year": 2021, "status": "held"}])
    indicators = pd.DataFrame([
        {"country_code": "JPN", "year": 2020, "population": 1, "gdp_usd": 1},
    ])

    aligned = assign_years(medals, games, indicators)
    assert aligned.loc[0, "held_year"] == 2021
    assert not aligned.loc[0, "indicator_available"]

    indicators.loc[len(indicators)] = ["JPN", 2021, 2, None]
    aligned = assign_years(medals, games, indicators)
    assert aligned.loc[0, "indicator_available"]


def test_pre_1960_games_are_unavailable() -> None:
    """Games before World Bank coverage must stay explicitly unavailable."""
    medals = pd.DataFrame([{"games_year": 1956, "country_code": "AUS"}])
    games = pd.DataFrame([{"games_year": 1956, "held_year": 1956, "status": "held"}])
    indicators = pd.DataFrame([
        {"country_code": "AUS", "year": 1960, "population": 100, "gdp_usd": 100},
    ])

    aligned = assign_years(medals, games, indicators)
    assert aligned.loc[0, "held_year"] == 1956
    assert not aligned.loc[0, "indicator_available"]


def test_stack_preserves_rows_and_calculates_total(tmp_path) -> None:
    """Stacking should keep the cleaned input row count while adding computed totals."""
    clean_path = tmp_path / "games_2020.csv"
    pd.DataFrame([
        {
            "games_year": 2020, "team_original": "Japan", "team_clean": "Japan",
            "country_code": "JPN", "mapping_type": "same", "rank_raw": 1,
            "gold": 3, "silver": 4, "bronze": 5, "total_raw": 12, "host_flag": True,
        },
        {
            "games_year": 2020, "team_original": "France", "team_clean": "France",
            "country_code": "FRA", "mapping_type": "same", "rank_raw": 2,
            "gold": 2, "silver": 1, "bronze": 1, "total_raw": 4, "host_flag": False,
        },
    ]).to_csv(clean_path, index=False)
    games = pd.DataFrame([{"games_year": 2020, "held_year": 2021, "status": "held"}])
    indicators = pd.DataFrame([
        {"country_code": "JPN", "year": 2021, "population": 1, "gdp_usd": None},
    ])

    stacked, raw_rows = stack_medals([clean_path], games, indicators)

    assert raw_rows == 2
    assert len(stacked) == raw_rows
    assert stacked["total_calc"].tolist() == [12, 4]
    assert stacked["held_year"].tolist() == [2021, 2021]
    assert stacked["indicator_available"].tolist() == [True, False]
