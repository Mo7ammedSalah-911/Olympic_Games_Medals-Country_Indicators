"""Tests for medal cleaning and repeatable cleaning logs."""

import pandas as pd

from src.clean import clean_rank_values
from src.cleaning_utils import CHANGELOG_COLUMNS, log_step
import src.cleaning_utils as cleaning_utils


def test_non_numeric_rank_does_not_shift_following_rank() -> None:
    """A dash remains missing and blank rows still tie with the last numeric rank."""
    ranks = clean_rank_values(pd.Series(["1", "2", "–", "", "3"]))

    assert ranks.iloc[[0, 1, 3, 4]].tolist() == [1, 2, 2, 3]
    assert pd.isna(ranks.iloc[2])


def test_cleaning_changelog_replaces_duplicate_step(tmp_path, monkeypatch) -> None:
    """Repeated runs update one rule row instead of appending duplicate evidence."""
    monkeypatch.setattr(cleaning_utils, "get_project_path", lambda key: tmp_path / key)

    log_step("remove_aggregates", "Country Code", "metadata region", 4, "Arab World", "rejected: aggregate")
    log_step("remove_aggregates", "Country Code", "metadata region", 5, "World", "rejected: aggregate")

    result = pd.read_csv(tmp_path / "reports" / "cleaning_changelog.csv")
    assert result.columns.tolist() == CHANGELOG_COLUMNS
    assert result.columns.tolist() == [
        "step", "column", "rule", "rows_affected", "before_example", "after_example"
    ]
    assert len(result) == 1
    assert result.loc[0, "rows_affected"] == 5
    assert result.loc[0, "before_example"] == "World"
