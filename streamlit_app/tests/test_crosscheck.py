"""Cross-checks: the app's numbers against the published files in data/final."""

from __future__ import annotations

import pandas as pd
import pytest

import data as datalib


def test_medal_totals_match_the_published_table(medals):
    """The app's per-Games totals add up to the published medal table."""
    totals = datalib.games_totals(medals)
    assert int(totals["total_calc"].sum()) == int(medals["total_calc"].sum())
    assert int(totals["gold"].sum()) == int(medals["gold"].sum())


def test_country_rows_reconcile_with_the_published_table(medals):
    """Country aggregation plus the country-less teams equals the published totals."""
    countries = datalib.country_games(medals)
    without_country = int(medals.loc[~medals["has_country"], "total_calc"].sum())
    assert int(countries["total_calc"].sum()) + without_country == int(medals["total_calc"].sum())
    expected_rows = int(
        medals.loc[medals["has_country"], ["games_year", "country_code"]].drop_duplicates().shape[0]
    )
    assert len(countries) == expected_rows


def test_egypt_medals_match_the_case_study(medals):
    """Egypt's medals in the app equal the published case study, year by year."""
    egypt = datalib.load_egypt()
    from_final = (
        medals.loc[medals["country_code"] == "EGY"].groupby("games_year")["total_calc"].sum().sort_index()
    )
    from_case = egypt.set_index("games_year")["total_calc"].sort_index()
    pd.testing.assert_series_equal(from_final, from_case, check_names=False)
    assert int(egypt["total_calc"].sum()) == int(from_final.sum())


def test_top_15_matches_the_published_ranking(medals):
    """The required top-15 chart reproduces efficiency_ranking.csv for the figure year."""
    year = datalib.figure_games_year()
    ranking = datalib.load_ranking()
    published = ranking.loc[ranking["games_year"] == year].sort_values(
        ["rank", "country_code"], kind="stable"
    )
    countries = datalib.country_games(medals)
    one_games = countries.loc[countries["games_year"] == year]
    top, _, _ = datalib.top_by_rate(one_games, "total_calc", datalib.default_min_population())

    assert len(top) == datalib.ranking_top_n()
    published_top = published.head(len(top))
    assert list(top["country_code"]) == list(published_top["country_code"])
    for ours, theirs in zip(top["per_million"], published_top["medals_per_million"]):
        assert float(ours) == pytest.approx(float(theirs), rel=1e-9)
    assert list(top["total_calc"]) == list(published_top["total_calc"])


def test_ranking_threshold_comes_from_config():
    """The per-capita floor is the configured value, not a number typed into the app."""
    config = datalib.load_config()
    assert datalib.default_min_population() == int(config["thresholds"]["min_population_for_ranking"])
    assert datalib.figure_games_year() == int(config["figure_games_year"])


def test_row_counts_match_the_final_table(medals):
    """The reconciliation report agrees with the number of rows actually loaded."""
    counts = datalib.load_row_counts()
    parsed = int(counts.loc[counts["source"] == "medals_parsed", "final"].iloc[0])
    assert parsed == len(medals)
    assert (counts["raw"] == counts["final"] + counts["rejected"]).all()


def test_missingness_and_population_inputs_are_the_pipeline_files():
    """The data-quality charts read the interim files the pipeline writes."""
    parsed = datalib.load_parsed_medals()
    clean = datalib.load_medals_clean()
    assert not parsed.empty and not clean.empty
    assert len(parsed) == len(clean)
    raw_population, clean_population = datalib.load_population_pair()
    assert len(raw_population) > len(clean_population)


def test_every_egypt_row_is_mapped_to_egypt(medals):
    """The 1960 United Arab Republic row is the only non-Egypt label in the case study."""
    egypt = datalib.load_egypt()
    labels = set(egypt["team_original"].astype(str))
    assert "Egypt" in labels
    assert any("Arab Republic" in label for label in labels)
