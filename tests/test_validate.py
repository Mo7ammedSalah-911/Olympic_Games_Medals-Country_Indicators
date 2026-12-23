"""Passing and failing cases for all validation checks."""

import pandas as pd
import pytest
import src.validate as validate_module

from src.validate import (
    check_total_raw, check_no_negative, check_team_unique, check_games_index,
    check_team_mapping, check_population, check_gdp, check_indicator_unique,
    check_no_aggregates, check_row_balance,
)


@pytest.mark.parametrize("check,passing,failing", [
    (check_total_raw,
     {"medals": pd.DataFrame([{"gold": 1, "silver": 2, "bronze": 3, "total_raw": 6}])},
     {"medals": pd.DataFrame([{"gold": 1, "silver": 2, "bronze": 3, "total_raw": 5}])}),
    (check_no_negative,
     {"medals": pd.DataFrame([{"gold": 1, "silver": 0, "bronze": 0}])},
     {"medals": pd.DataFrame([{"gold": -1, "silver": 0, "bronze": 0}])}),
    (check_team_unique,
     {"medals": pd.DataFrame([{"games_year": 2024, "team_original": "Egypt"}])},
     {"medals": pd.DataFrame([{"games_year": 2024, "team_original": "Egypt"}, {"games_year": 2024, "team_original": "Egypt"}])}),
    (check_games_index,
     {"medals": pd.DataFrame([{"games_year": 2024}]), "games_index": pd.DataFrame([{"games_year": 2024, "status": "held"}])},
     {"medals": pd.DataFrame([{"games_year": 2030}]), "games_index": pd.DataFrame([{"games_year": 2024, "status": "held"}])}),
    (check_team_mapping,
     {"medals_clean": pd.DataFrame([{"team_original": "A", "country_code": "EGY"}])},
     {"medals_clean": pd.DataFrame([{"team_original": "A", "country_code": None}])}),
    (check_population,
     {"indicators_long": pd.DataFrame([{"population": 100}])},
     {"indicators_long": pd.DataFrame([{"population": -1}])}),
    (check_gdp,
     {"indicators_long": pd.DataFrame([{"gdp_usd": 100}])},
     {"indicators_long": pd.DataFrame([{"gdp_usd": 0}])}),
    (check_indicator_unique,
     {"indicators_long": pd.DataFrame([{"country_code": "EGY", "year": 2024}])},
     {"indicators_long": pd.DataFrame([{"country_code": "EGY", "year": 2024}, {"country_code": "EGY", "year": 2024}])}),
    (check_no_aggregates,
     {
         "final": pd.DataFrame([{"country_code": "EGY"}]),
         "wb_country_metadata": pd.DataFrame([{"Country Code": "WLD", "Region": ""}]),
     },
     {
         "final": pd.DataFrame([{"country_code": "WLD"}]),
         "wb_country_metadata": pd.DataFrame([{"Country Code": "WLD", "Region": ""}]),
     }),
])
def test_validation_pass_and_fail(check, passing, failing) -> None:
    assert len(check(passing)) == 0
    assert len(check(failing)) > 0


def test_raw_final_rejected_balance_pass_and_fail(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(validate_module, "PROJECT_ROOT", tmp_path)
    reports = tmp_path / "reports"
    reports.mkdir()
    pd.DataFrame([
        {"source": "population", "raw": 10, "final": 8, "rejected": 2}
    ]).to_csv(reports / "row_counts.csv", index=False)
    assert len(check_row_balance({})) == 0
    pd.DataFrame([
        {"source": "population", "raw": 10, "final": 7, "rejected": 2}
    ]).to_csv(reports / "row_counts.csv", index=False)
    assert len(check_row_balance({})) == 1


def test_full_validation_fails_when_required_inputs_are_missing(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(validate_module, "PROJECT_ROOT", tmp_path)

    with pytest.raises(RuntimeError, match="checks cannot be skipped"):
        validate_module.validate_stage()

    report = (tmp_path / "reports" / "validation_report.md").read_text(encoding="utf-8")
    assert "SKIPPED" in report


def test_bahrain_must_appear_in_the_2024_ranking() -> None:
    """The BRN to BHR mapping is only proven if Bahrain reaches the published ranking."""
    from src.validate import check_bahrain_ranking

    present = pd.DataFrame({"country_code": ["BHR", "USA"], "games_year": [2024, 2024]})
    assert check_bahrain_ranking({"efficiency_ranking": present}).empty

    missing = pd.DataFrame({"country_code": ["USA"], "games_year": [2024]})
    failures = check_bahrain_ranking({"efficiency_ranking": missing})
    assert len(failures) == 1
    assert failures.loc[0, "country_code"] == "BHR"


def test_teams_without_country_reports_a_reason() -> None:
    """An unmapped team is published with the reason recorded in the mapping table."""
    from src.integrate import teams_without_country

    final = pd.DataFrame({
        "team_original": ["Soviet Union", "Egypt"],
        "mapping_type": ["no_current_country", "same"],
        "games_year": [1952, 2024],
    })
    mapping = pd.DataFrame({
        "team_original": ["Soviet Union"],
        "noc_code": ["URS"],
        "mapping_type": ["no_current_country"],
        "note": ["predecessor state with several successors"],
    })

    table = teams_without_country(final, mapping)

    assert list(table["team_original"]) == ["Soviet Union"]
    assert table.loc[0, "noc_code"] == "URS"
    assert table.loc[0, "reason"] == "predecessor state with several successors"
