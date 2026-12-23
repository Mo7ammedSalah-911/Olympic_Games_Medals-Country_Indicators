"""Unit tests for the aggregation rules the dashboard must get right."""

from __future__ import annotations

import math

import pandas as pd
import pytest

import data as datalib
from components import filters as filter_bar


def test_total_calc_is_the_sum_of_its_parts(medals):
    """total_calc is the column the whole app totals, so it must agree with the parts."""
    assert (medals["total_calc"] == medals["gold"] + medals["silver"] + medals["bronze"]).all()


def test_east_and_west_germany_become_one_country_row(medals):
    """Two teams mapped to one country in the same Games must not stay as two rows."""
    countries = datalib.country_games(medals)
    for year in (1968, 1972, 1976, 1988):
        source = medals.loc[(medals["games_year"] == year) & (medals["country_code"] == "DEU")]
        assert len(source) == 2, f"{year} should have two German teams"
        grouped = countries.loc[(countries["games_year"] == year) & (countries["country_code"] == "DEU")]
        assert len(grouped) == 1
        assert int(grouped["total_calc"].iloc[0]) == int(source["total_calc"].sum())
        assert int(grouped["gold"].iloc[0]) == int(source["gold"].sum())
        assert int(grouped["silver"].iloc[0]) == int(source["silver"].sum())
        assert int(grouped["bronze"].iloc[0]) == int(source["bronze"].sum())


def test_population_is_counted_once_per_country_and_year(medals):
    """Population must not be doubled when two teams share one country in a Games."""
    countries = datalib.country_games(medals)
    row = countries.loc[(countries["games_year"] == 1972) & (countries["country_code"] == "DEU")].iloc[0]
    source = medals.loc[(medals["games_year"] == 1972) & (medals["country_code"] == "DEU")]
    assert float(row["population"]) == pytest.approx(float(source["population"].max()))
    assert float(row["population"]) < float(source["population"].sum())
    assert float(row["gdp_usd"]) == pytest.approx(float(source["gdp_usd"].max()))


def test_population_is_never_summed_across_years(medals):
    """Each country row keeps its own year's population; nothing adds the years together."""
    countries = datalib.country_games(medals)
    germany = countries.loc[countries["country_code"] == "DEU"].sort_values("games_year")
    source = medals.loc[medals["country_code"] == "DEU"].groupby("games_year")["population"].max()
    for row in germany.itertuples():
        expected = source.get(row.games_year)
        if expected is None or (isinstance(expected, float) and math.isnan(expected)):
            assert math.isnan(float(row.population))
        else:
            assert float(row.population) == pytest.approx(float(expected))
    with_population = germany["population"].dropna()
    assert len(with_population) < len(germany), "Games before 1960 must have no population value"
    assert with_population.sum() > with_population.max(), "the yearly values are separate, not one total"


def test_rates_use_the_single_year_population(medals):
    """medals per million divides the country-year medals by that year's population."""
    countries = datalib.country_games(medals)
    rated = datalib.add_rates(countries, "total_calc")
    sample = rated.dropna(subset=["population"]).iloc[0]
    expected = float(sample["total_calc"]) / (float(sample["population"]) / 1_000_000)
    assert float(sample["per_million"]) == pytest.approx(expected)
    expected_gdp = float(sample["total_calc"]) / (float(sample["gdp_usd"]) / 1_000_000_000)
    assert float(sample["per_billion_gdp"]) == pytest.approx(expected_gdp)


def test_missing_population_stays_missing_not_zero(medals):
    """A Games before 1960 has no indicator: the rate must be NaN, never 0."""
    egypt = datalib.load_egypt()
    before = egypt.loc[egypt["games_year"] < 1960]
    assert not before.empty
    rated = datalib.add_rates(before, "total_calc")
    assert rated["per_million"].isna().all()
    assert datalib.format_rate(float("nan")) == datalib.NO_DATA
    assert datalib.format_count(None) == datalib.NO_DATA


def test_historical_teams_stay_in_totals_and_leave_country_tables(medals):
    """The Soviet Union counts in medal totals but has no country row to rank."""
    countries = datalib.country_games(medals)
    assert "URS" not in set(countries["country_code"].dropna())
    total_1980 = datalib.games_totals(medals).loc[
        datalib.games_totals(medals)["games_year"] == 1980, "total_calc"
    ].iloc[0]
    assert int(total_1980) == int(medals.loc[medals["games_year"] == 1980, "total_calc"].sum())
    assert (medals["games_year"] == 1980).sum() > 0


def test_country_aggregation_loses_no_medals(medals):
    """Every medal is either in a country row or in a team row with no country."""
    countries = datalib.country_games(medals)
    without_country = medals.loc[~medals["has_country"], "total_calc"].sum()
    assert int(countries["total_calc"].sum()) + int(without_country) == int(medals["total_calc"].sum())


def test_include_historical_toggle_removes_only_teams_without_a_country(medals, default_filters):
    """Turning historical teams off drops exactly the rows with no country code."""
    with_teams = filter_bar.apply(medals, default_filters)
    hidden = dict(default_filters, include_historical=False)
    without_teams = filter_bar.apply(medals, hidden)
    assert len(with_teams) - len(without_teams) == int((~medals["has_country"]).sum())
    assert without_teams["has_country"].all()


def test_2020_games_were_held_in_2021(medals):
    """The 2020 edition carries held_year 2021 and the label says so."""
    rows = medals.loc[medals["games_year"] == 2020]
    assert not rows.empty
    assert set(rows["held_year"]) == {2021}
    assert datalib.games_label(2020, 2021) == "2020 (held 2021)"
    assert datalib.games_label(2024, 2024) == "2024"


def test_year_filter_keeps_only_the_selected_games(medals, default_filters):
    """A single-year filter returns exactly that Games."""
    single = dict(default_filters, years=(2024, 2024))
    frame = filter_bar.apply(medals, single)
    assert set(frame["games_year"]) == {2024}


def test_top_by_rate_respects_the_population_floor(medals):
    """The per-capita ranking drops countries under the floor and counts what it dropped."""
    countries = datalib.country_games(medals)
    one_games = countries.loc[countries["games_year"] == 2024]
    top, missing_population, below_floor = datalib.top_by_rate(one_games, "total_calc", 1_000_000)
    assert len(top) == datalib.ranking_top_n()
    assert (top["population"] >= 1_000_000).all()
    assert top["per_million"].notna().all()
    assert top["per_million"].is_monotonic_decreasing
    assert missing_population == int(one_games["population"].isna().sum())
    assert missing_population + below_floor + len(one_games) >= len(top)

    loose, loose_missing, _ = datalib.top_by_rate(one_games, "total_calc", 0)
    assert len(loose) == datalib.ranking_top_n()
    assert loose_missing == missing_population
    assert float(loose["per_million"].max()) >= float(top["per_million"].max())
    assert float(loose["population"].min()) < 1_000_000, "without a floor, tiny countries reach the top"


def test_region_filter_drops_teams_without_a_region(medals, default_filters):
    """A region filter cannot keep rows that have no region."""
    europe = dict(default_filters, regions=["Europe"])
    frame = filter_bar.apply(medals, europe)
    assert set(frame["region"]) == {"Europe"}


def test_country_filter_limits_rows_to_that_country(medals, default_filters):
    egypt = dict(default_filters, countries=["Egypt"])
    frame = filter_bar.apply(medals, egypt)
    assert set(frame["name_common"]) == {"Egypt"}
    assert int(frame["total_calc"].sum()) == int(datalib.load_egypt()["total_calc"].sum())


def test_wealth_model_reports_sample_size_and_r2(medals):
    """The over/under performer model reports n and R² and never claims causality."""
    countries = datalib.country_games(medals)
    one_games = countries.loc[countries["games_year"] == 2024]
    model = datalib.fit_wealth_model(one_games, "total_calc")
    assert model["n"] >= 4
    assert 0.0 <= model["r2"] <= 1.0
    assert len(model["frame"]) == model["n"]
    assert "residual_log" in model["frame"].columns


def test_host_effect_uses_the_host_flag(medals):
    """Every Games has exactly one host row and the effect table covers them."""
    countries = datalib.country_games(medals)
    hosts = datalib.host_effect(medals, "total_calc")
    assert not hosts.empty
    assert hosts["games_year"].is_unique
    assert set(hosts["games_year"]).issubset(set(countries["games_year"]))
    assert hosts["share"].between(0, 1).all()


def test_games_totals_are_per_games(medals):
    """Per-Games totals are one row per edition, in order."""
    totals = datalib.games_totals(medals)
    assert totals["games_year"].is_monotonic_increasing
    assert totals["games_year"].is_unique
    assert int(totals["total_calc"].sum()) == int(medals["total_calc"].sum())


def test_missingness_comparison_uses_shared_columns():
    """The before/after comparison only uses columns present in both tables."""
    missing = datalib.missingness_before_after()
    assert not missing.empty
    assert set(missing["column"]).issubset(set(datalib.MISSINGNESS_COLUMNS))
    assert (missing["before"] >= 0).all() and (missing["before"] <= 100).all()


def test_validation_report_parses_every_check():
    """Every check row in the markdown report is parsed, and all of them passed.

    The count comes from the report itself: the fix branch added checks, and a
    hard-coded number would have hidden that.
    """
    validation = datalib.load_validation()
    report = (datalib.REPORTS_DIR / "validation_report.md").read_text(encoding="utf-8")
    rows = [
        line
        for line in report.splitlines()
        if line.strip().startswith("|") and "---" not in line and "| Name |" not in line
    ]
    assert len(validation) == len(rows)
    assert len(validation) >= 10
    assert set(validation["status"]) == {"PASSED"}
    assert validation["failing_rows"].fillna(0).sum() == 0


def test_merge_log_is_reshaped_into_outcomes():
    """The merge log gives matched and one-side-only counts for each merge."""
    merge_log = datalib.load_merge_log()
    counts = datalib.merge_side_counts(merge_log)
    assert set(counts["outcome"]) == {"Matched", "Left only", "Right only"}
    for row in merge_log.itertuples():
        subset = counts.loc[counts["merge"] == row.name]
        assert int(subset.loc[subset["outcome"] == "Matched", "rows"].iloc[0]) == int(row.matched_rows)
        assert int(subset["rows"].sum()) == int(row.matched_rows + row.left_only_rows + row.right_only_rows)
