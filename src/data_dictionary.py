"""Build a data dictionary directly from the integrated final medal table."""

from pathlib import Path

import pandas as pd

from .config import PROJECT_ROOT, get
from .integrate import MissingDependencyError
from .logging_setup import get_logger


LOGGER = get_logger("data_dictionary")
DICTIONARY_COLUMNS = ["column", "type", "description", "source", "example", "allowed_values"]
DESCRIPTIONS = {
    "games_year": ("Olympic Games year shown in the source medal table.", "Wikipedia medal tables"),
    "held_year": ("Calendar year the Games were actually held.", "games_index.csv"),
    "team_original": ("Original cleaned team label used in the medal table.", "Wikipedia medal tables"),
    "team_clean": ("Normalized team label used for matching.", "Wikipedia medal tables"),
    "country_code": ("ISO alpha-3 country code assigned by the reviewed team mapping.", "team_mapping.csv"),
    "mapping_type": ("Mapping decision category; no-current-country rows are excluded from country rankings.", "team_mapping.csv"),
    "rank_raw": ("Rank label as published in the medal table.", "Wikipedia medal tables"),
    "rank_clean": ("Numeric rank; an empty source rank inherits the previous rank as a tie.", "Derived from rank_raw"),
    "gold": ("Gold medals credited to the team.", "Wikipedia medal tables"),
    "silver": ("Silver medals credited to the team.", "Wikipedia medal tables"),
    "bronze": ("Bronze medals credited to the team.", "Wikipedia medal tables"),
    "total_raw": ("Medal total as published in the medal table.", "Wikipedia medal tables"),
    "total_calc": ("Computed total: gold plus silver plus bronze.", "Derived from medal counts"),
    "host_flag": ("Whether the source marks the team as the host.", "Wikipedia medal tables"),
    "indicator_available": ("Whether held-year population or GDP is available for this country.", "World Bank indicators"),
    "name_common": ("Common country name from REST Countries.", "REST Countries v5"),
    "region": ("REST Countries geographic region.", "REST Countries v5"),
    "subregion": ("REST Countries geographic subregion.", "REST Countries v5"),
    "population": ("Population in the Games held year; missing values are not imputed.", "World Bank SP.POP.TOTL"),
    "gdp_usd": ("GDP in current US dollars for the Games held year.", "World Bank NY.GDP.MKTP.CD"),
}


def _format_example(value: object) -> str:
    """Render a source example as plain text so the CSV remains readable and portable."""
    return "" if pd.isna(value) else str(value)


def _allowed_values(series: pd.Series) -> str:
    """Describe observed categorical values or numeric ranges from the actual final dataset."""
    present = series.dropna()
    if present.empty:
        return "No non-missing values in current final dataset"
    if pd.api.types.is_numeric_dtype(series):
        numeric = pd.to_numeric(present, errors="coerce").dropna()
        if numeric.empty:
            return "Observed values in current final dataset"
        return (
            f"Observed range {numeric.min()} to {numeric.max()}; "
            f"missing values {int(series.isna().sum())}"
        )
    values = sorted(str(value) for value in present.unique())
    return ", ".join(values) if len(values) <= 20 else f"{len(values)} observed values"


def build_data_dictionary(final: pd.DataFrame) -> pd.DataFrame:
    """Describe every final column from its dtype and example so the dictionary cannot drift."""
    rows = []
    for column in final.columns:
        description, source = DESCRIPTIONS.get(
            column, ("Column retained from the integrated project data.", "Integrated final dataset")
        )
        example = next((value for value in final[column] if pd.notna(value)), "")
        rows.append({
            "column": column,
            "type": str(final[column].dtype),
            "description": description,
            "source": source,
            "example": _format_example(example),
            "allowed_values": _allowed_values(final[column]),
        })
    dictionary = pd.DataFrame(rows, columns=DICTIONARY_COLUMNS)
    validate_dictionary_columns(final.columns, dictionary)
    return dictionary


def build_text_feature_rows(features: pd.DataFrame) -> pd.DataFrame:
    """Describe the text-feature columns from the saved feature table itself."""
    from .text_features import TEXT_FEATURE_DESCRIPTIONS

    rows = []
    for column in features.columns:
        if column in {"games_year", "team_original", "country_code"}:
            continue
        description, source = TEXT_FEATURE_DESCRIPTIONS.get(
            column, ("Text feature computed from the team label.", "medals_text_features.csv")
        )
        example = next((value for value in features[column] if pd.notna(value)), "")
        rows.append({
            "column": column,
            "type": str(features[column].dtype),
            "description": description,
            "source": source,
            "example": _format_example(example),
            "allowed_values": _allowed_values(features[column]),
        })
    return pd.DataFrame(rows, columns=DICTIONARY_COLUMNS)


def validate_dictionary_columns(
    final_columns: pd.Index | list[str],
    dictionary: pd.DataFrame,
) -> None:
    """Fail publication when even one final dataset column lacks a dictionary entry."""
    if "column" not in dictionary.columns:
        raise ValueError("Data dictionary is missing its column field")
    missing = sorted(set(final_columns).difference(dictionary["column"].astype(str)))
    if missing:
        raise ValueError(f"Data dictionary is missing final columns: {missing}")


def write_data_dictionary(final: pd.DataFrame, output_path: Path | None = None) -> Path:
    """Write the final dataset's data dictionary after integration has created the source table."""
    output_path = output_path or (
        PROJECT_ROOT / str(get("paths", "final")) / "data_dictionary.csv"
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    dictionary = build_data_dictionary(final)
    dictionary.to_csv(output_path, index=False, encoding="utf-8")
    LOGGER.info("Wrote data dictionary for %d final columns to %s", len(dictionary), output_path)
    return output_path


def data_dictionary_stage(sample_n: int | None = None, **_: object) -> None:
    """Load the integrated dataset and write its dictionary as a saved-data pipeline stage."""
    final_dir = PROJECT_ROOT / str(get("paths", "final"))
    if sample_n is not None:
        final_dir = final_dir / "sample"
    final_path = final_dir / "medals_by_games_team.csv"
    if not final_path.exists():
        raise MissingDependencyError(f"Integrated final table is missing: {final_path}")
    path = write_data_dictionary(pd.read_csv(final_path), final_dir / "data_dictionary.csv")
    interim = PROJECT_ROOT / str(get("paths", "interim"))
    if sample_n is not None:
        interim = interim / "sample"
    features_path = interim / "medals_text_features.csv"
    if not features_path.exists():
        LOGGER.warning("Text feature table is missing; the dictionary documents final columns only")
        return
    dictionary = pd.read_csv(path, keep_default_na=False)
    extra = build_text_feature_rows(pd.read_csv(features_path))
    combined = pd.concat([dictionary, extra], ignore_index=True)
    combined = combined.drop_duplicates(subset=["column"], keep="first")
    combined.to_csv(path, index=False, encoding="utf-8")
    LOGGER.info("Data dictionary now documents %d columns (%d text features)",
                len(combined), len(combined) - len(dictionary))


def main() -> None:
    """Run dictionary generation directly when invoked as a module."""
    data_dictionary_stage()


if __name__ == "__main__":
    main()
