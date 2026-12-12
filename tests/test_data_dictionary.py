"""Tests that the dictionary remains complete for the published table."""

import pandas as pd
import pytest

from src.data_dictionary import build_data_dictionary, validate_dictionary_columns


def test_dictionary_covers_every_final_column() -> None:
    """Dictionary generation should include every column in the input final dataset."""
    final = pd.DataFrame({"games_year": [2024], "team_original": ["Egypt"]})

    dictionary = build_data_dictionary(final)

    assert dictionary["column"].tolist() == ["games_year", "team_original"]


def test_missing_final_column_fails_dictionary_validation() -> None:
    """A schema change without a matching dictionary row should fail publication."""
    dictionary = pd.DataFrame({"column": ["games_year"]})

    with pytest.raises(ValueError, match="missing final columns"):
        validate_dictionary_columns(
            pd.Index(["games_year", "indicator_available"]),
            dictionary,
        )
