"""Tests for the fuzzy review file (candidates only, never an automatic mapping)."""

import pandas as pd
import pytest

from src.config import get
from src.team_mapping import (
    FUZZY_REVIEW_COLUMNS,
    write_fuzzy_review,
)


@pytest.fixture()
def reference(tmp_path):
    """A small reviewed name list standing in for data/reference/noc_code_crosswalk.csv."""
    path = tmp_path / "noc_code_crosswalk.csv"
    pd.DataFrame({
        "team_name": ["Australia", "Ceylon", "Taiwan", "Soviet Union", "Egypt"],
        "noc_code": ["AUS", "CEY", "TWN", "URS", "EGY"],
    }).to_csv(path, index=False)
    return path


@pytest.fixture()
def inventory():
    """Two teams, one of which has a near-duplicate name in the reference list."""
    return pd.DataFrame({
        "team_original": ["Australasia", "Egyptt"],
        "noc_code": ["ANZ", "EGY"],
        "games_count": [4, 1],
        "games_years": ["2012, 2016, 2020, 2024", "1948"],
    })


def test_fuzzy_review_has_the_review_columns_and_no_duplicates(tmp_path, inventory, reference):
    """The review file is a stable contract: fixed columns and one row per candidate."""
    output = tmp_path / "fuzzy_review.csv"

    review = write_fuzzy_review(inventory, output=output, reference_path=reference)

    assert list(review.columns) == FUZZY_REVIEW_COLUMNS
    assert output.exists()
    assert not review.duplicated(["team", "noc_code", "candidate"]).any()
    assert set(review["team"]) == {"Australasia", "Egyptt"}


def test_fuzzy_candidates_never_carry_a_decision_or_a_reviewer(tmp_path, inventory, reference):
    """Every candidate starts undecided: the decision and the reviewer belong to a person."""
    review = write_fuzzy_review(inventory, output=tmp_path / "f.csv", reference_path=reference)

    assert review["decision"].eq("pending").all()
    assert review["reviewer"].eq("unassigned").all()
    assert review["suggested_decision"].isin(["accept", "review", "reject"]).all()
    assert review["suggested_reason"].str.len().gt(0).all()


def test_scores_respect_the_configured_threshold(tmp_path, inventory, reference):
    """The candidate cut-off is thresholds.fuzzy_threshold from config.yaml."""
    threshold = int(get("thresholds", "fuzzy_threshold"))

    review = write_fuzzy_review(inventory, output=tmp_path / "f.csv", reference_path=reference)

    assert review["score"].min() >= threshold
    assert review["score"].max() < 100


def test_rerun_keeps_a_decision_written_by_a_human(tmp_path, inventory, reference):
    """A reviewer's decision survives the next pipeline run instead of being overwritten."""
    output = tmp_path / "fuzzy_review.csv"
    first = write_fuzzy_review(inventory, output=output, reference_path=reference)
    assert not first.empty
    stored = pd.read_csv(output, dtype="string")
    stored.loc[0, "decision"] = "accept"
    stored.loc[0, "reason"] = "reviewed by R4"
    stored.loc[0, "reviewer"] = "R4"
    stored.to_csv(output, index=False)
    decided = (stored.loc[0, "team"], stored.loc[0, "noc_code"], stored.loc[0, "candidate"])

    second = write_fuzzy_review(inventory, output=output, reference_path=reference)

    row = second.loc[
        second["team"].eq(decided[0])
        & second["noc_code"].eq(decided[1])
        & second["candidate"].eq(decided[2])
    ].iloc[0]
    assert row["decision"] == "accept"
    assert row["reason"] == "reviewed by R4"
    assert row["reviewer"] == "R4"


def test_fuzzy_review_runs_from_an_empty_interim(tmp_path):
    """With nothing parsed yet the stage still writes a valid, empty review file."""
    empty_interim = tmp_path / "data" / "interim"
    empty_interim.mkdir(parents=True)

    review = write_fuzzy_review(
        pd.DataFrame(columns=["team_original", "noc_code"]),
        output=empty_interim / "fuzzy_review.csv",
    )

    assert review.empty
    written = pd.read_csv(empty_interim / "fuzzy_review.csv")
    assert list(written.columns) == FUZZY_REVIEW_COLUMNS
    assert written.empty


def test_missing_reference_file_does_not_invent_candidates(tmp_path, inventory):
    """No reference list means no candidates, not a guessed name."""
    review = write_fuzzy_review(
        inventory,
        output=tmp_path / "f.csv",
        reference_path=tmp_path / "absent.csv",
    )

    assert review.empty


def test_a_fuzzy_candidate_is_never_applied_to_the_mapping(tmp_path, inventory, reference):
    """A candidate name in the review file cannot change a medal row's country code."""
    from src.team_mapping import apply_team_mapping

    output = tmp_path / "fuzzy_review.csv"
    review = write_fuzzy_review(inventory, output=output, reference_path=reference)
    assert not review.empty

    medals = pd.DataFrame({"team_clean": ["Australasia"], "noc_code": ["ANZ"], "gold": [1]})
    mapping = pd.DataFrame({
        "team_original": ["Australasia"],
        "noc_code": ["ANZ"],
        "country_code": [pd.NA],
        "mapping_type": ["no_current_country"],
    })

    mapped = apply_team_mapping(medals, mapping)

    assert mapped.loc[0, "mapping_type"] == "no_current_country"
    assert pd.isna(mapped.loc[0, "country_code"])


def test_the_committed_review_file_carries_a_human_decision():
    """The review file in the repo is signed off, not left pending.

    Guards the committed evidence: a rerun keeps a human decision, so a pending row
    in data/interim/fuzzy_review.csv means the sign-off was lost or never made.
    """
    from src.config import PROJECT_ROOT

    path = PROJECT_ROOT / "data" / "interim" / "fuzzy_review.csv"
    review = pd.read_csv(path, dtype="string", keep_default_na=False)

    assert not review.empty
    assert not review["decision"].eq("pending").any()
    assert set(review["decision"]).issubset({"accept", "reject"})
    assert review["reason"].str.len().gt(0).all()
    assert review["reviewer"].ne("unassigned").all()
    assert set(review["reviewer"]) == {"محمد صلاح محمد احمد"}
