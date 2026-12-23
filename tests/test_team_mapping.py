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


def test_config_manual_mappings_cover_the_renamed_teams() -> None:
    """BRN, CEY, RCF and TWN are decided in config.yaml, not hard-coded in the module."""
    from src.team_mapping import MAPPING_COLUMNS, _apply_config_decisions

    mapping = pd.DataFrame([
        {"team_original": name, "noc_code": code, "games_years": "", "country_code": pd.NA,
         "mapping_type": "no_current_country", "note": "no direct CIOC match"}
        for name, code in [("Bahrain", "BRN"), ("Ceylon", "CEY"), ("Formosa", "RCF"),
                           ("Taiwan", "TWN"), ("United Arab Republic", "RAU")]
    ])[MAPPING_COLUMNS]

    result = _apply_config_decisions(mapping).set_index("noc_code")

    assert result.loc["BRN", "country_code"] == "BHR"
    assert result.loc["CEY", "country_code"] == "LKA"
    assert result.loc["RCF", "country_code"] == "TWN"
    assert result.loc["TWN", "country_code"] == "TWN"
    assert result.loc["RAU", "country_code"] == "EGY"
    assert result.loc["CEY", "mapping_type"] == "historical_to_current"


def test_no_team_is_both_mapped_and_listed_as_unmapped() -> None:
    """config.yaml is the single source of truth: a manual mapping wins over the unmapped list."""
    from src.config import get

    manual = set(get("cleaning", "manual_team_mappings"))
    unmapped = set(get("cleaning", "no_current_country_nocs"))

    assert not manual & unmapped


def test_every_unmapped_team_has_a_stated_reason() -> None:
    """Each code kept without a country carries its own reason for the report."""
    from src.config import get

    reasons = get("cleaning", "no_current_country_reasons")
    unmapped = get("cleaning", "no_current_country_nocs")

    assert set(unmapped) <= set(reasons)
    assert all(str(reasons[code]).strip() for code in unmapped)
