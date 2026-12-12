"""Tests for exact team mapping joins."""

import pandas as pd

from src.team_mapping import _merge_saved_decisions, apply_team_mapping


def test_mapping_left_join_preserves_all_medal_rows() -> None:
    """Unmapped historical teams remain present with an explicit mapping type."""
    medals = pd.DataFrame({
        "team_clean": ["Egypt", "Soviet Union"],
        "noc_code": ["EGY", "URS"],
        "gold": [1, 2],
    })
    mapping = pd.DataFrame({
        "team_original": ["Egypt", "Soviet Union"],
        "noc_code": ["EGY", "URS"],
        "country_code": ["EGY", pd.NA],
        "mapping_type": ["same", "no_current_country"],
    })

    result = apply_team_mapping(medals, mapping)

    assert len(result) == len(medals)
    assert result["mapping_type"].tolist() == ["same", "no_current_country"]


def test_configured_historical_mapping_replaces_stale_saved_decision(tmp_path) -> None:
    """The explicit RAU decision takes precedence over an old unmapped row."""
    generated = pd.DataFrame([{
        "team_original": "United Arab Republic",
        "noc_code": "RAU",
        "games_years": "1960",
        "country_code": "EGY",
        "mapping_type": "historical_to_current",
        "note": "configured historical mapping",
    }])
    saved = generated.copy()
    saved.loc[0, ["country_code", "mapping_type", "note"]] = [
        pd.NA, "no_current_country", "old saved decision",
    ]
    mapping_path = tmp_path / "team_mapping.csv"
    saved.to_csv(mapping_path, index=False)

    result = _merge_saved_decisions(generated, mapping_path)

    assert result.loc[0, "country_code"] == "EGY"
    assert result.loc[0, "mapping_type"] == "historical_to_current"
