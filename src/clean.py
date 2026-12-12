"""Clean medal and World Bank inputs while preserving rejected rows for reconciliation."""

from pathlib import Path
from typing import Any

import pandas as pd

from .config import PROJECT_ROOT, get
from .integrate import MissingDependencyError
from .logging_setup import get_logger
from .team_mapping import apply_team_mapping, team_mapping_stage


LOGGER = get_logger("clean")
MEDALS_CLEAN_COLUMNS = [
    "games_year", "team_original", "team_clean", "country_code", "mapping_type",
    "rank_raw", "gold", "silver", "bronze", "total_raw", "host_flag",
]


class CleaningError(RuntimeError):
    """Raised when source data cannot satisfy the cleaning contract."""


def _configured_path(key: str) -> Path:
    """Resolve data paths from config so saved-data stages work in a different checkout."""
    return PROJECT_ROOT / str(get("paths", key))


def _write_rejections(frame: pd.DataFrame, path: Path) -> None:
    """Write even an empty rejection table so row-count checks have a stable schema."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if "reject_reason" not in frame.columns:
        frame = frame.copy()
        frame["reject_reason"] = pd.Series(dtype="string")
    frame.to_csv(path, index=False, encoding="utf-8")


def _clean_worldbank(
    source_name: str,
    output_name: str,
    rejected_name: str,
    metadata: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Remove only metadata-identified aggregates and retain all other source rows."""
    interim = _configured_path("interim")
    source_path = interim / source_name
    if not source_path.exists():
        raise MissingDependencyError(f"World Bank input is missing: {source_path}")
    frame = pd.read_csv(source_path)
    if "Country Code" not in frame:
        raise CleaningError(f"{source_name} is missing Country Code")
    if not {"Country Code", "Region"}.issubset(metadata.columns):
        raise CleaningError("wb_country_metadata.csv must contain Country Code and Region")

    empty_region = metadata["Region"].fillna("").astype(str).str.strip().eq("")
    aggregate_codes = set(metadata.loc[empty_region, "Country Code"].dropna().astype(str))
    aggregate_codes.update(
        str(code) for code in get("cleaning", "reviewed_aggregate_codes")
    )
    rejected_mask = frame["Country Code"].astype(str).isin(aggregate_codes)
    rejected = frame.loc[rejected_mask].copy()
    rejected["reject_reason"] = "aggregate"
    cleaned = frame.loc[~rejected_mask].copy()
    overrides = {
        str(old): str(new)
        for old, new in get("cleaning", "wb_code_overrides").items()
    }
    if overrides:
        cleaned["Country Code"] = cleaned["Country Code"].replace(overrides)

    cleaned.to_csv(interim / output_name, index=False, encoding="utf-8")
    _write_rejections(rejected, _configured_path("rejected") / rejected_name)
    LOGGER.info(
        "%s shape before=%s after aggregate removal=%s rejected=%d",
        source_name, frame.shape, cleaned.shape, len(rejected),
    )
    return frame, cleaned


def _clean_medal_file(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Coerce medal counts and reject invalid rows so downstream totals use real integers."""
    source = pd.read_csv(path, dtype={"noc_code": "string"})
    required = {
        "games_year", "team_text_clean", "noc_code", "rank_raw", "gold",
        "silver", "bronze", "total_raw", "host_flag",
    }
    missing = required.difference(source.columns)
    if missing:
        raise CleaningError(f"{path.name} is missing parsed columns: {sorted(missing)}")
    source["games_year"] = pd.to_numeric(source["games_year"], errors="coerce")
    count_columns = [str(column) for column in get("cleaning", "medal_columns")]
    valid = source["games_year"].notna()
    numeric_counts: dict[str, pd.Series] = {}
    for column in count_columns:
        values = pd.to_numeric(
            source[column].astype("string").str.replace(",", "", regex=False),
            errors="coerce",
        )
        numeric_counts[column] = values
        valid &= values.notna() & values.mod(1).eq(0)
    rejected = source.loc[~valid].copy()
    rejected["reject_reason"] = "invalid games year or medal count"
    accepted = source.loc[valid].copy()
    for column, values in numeric_counts.items():
        accepted[column] = values.loc[valid].astype("int64")
    accepted["games_year"] = accepted["games_year"].astype("int64")
    accepted["team_original"] = accepted["team_text_clean"].fillna("").astype(str).str.strip()
    accepted["team_clean"] = accepted["team_original"]
    accepted = apply_team_mapping(accepted)
    if accepted["mapping_type"].isna().any():
        raise CleaningError(f"team_mapping.csv does not cover every team in {path.name}")

    duplicate = accepted.duplicated(["games_year", "team_original"], keep="first")
    if duplicate.any():
        duplicate_rows = accepted.loc[duplicate].copy()
        duplicate_rows["reject_reason"] = "duplicate Games/team; first source row retained"
        rejected = pd.concat([rejected, duplicate_rows], ignore_index=True, sort=False)
        accepted = accepted.loc[~duplicate].copy()
    return accepted[MEDALS_CLEAN_COLUMNS], rejected


def clean_stage(**_: Any) -> None:
    """Create cleaned wide tables and per-Games medals before later stages reshape or rank them."""
    interim = _configured_path("interim")
    parsed_dir = interim / "medals_parsed"
    parsed_files = sorted(parsed_dir.glob("games_*.csv")) if parsed_dir.exists() else []
    if not parsed_files:
        raise MissingDependencyError(f"No parsed Games inputs found in {parsed_dir}")
    metadata_path = interim / "wb_country_metadata.csv"
    if not metadata_path.exists():
        raise MissingDependencyError(f"World Bank country metadata is missing: {metadata_path}")
    metadata = pd.read_csv(metadata_path)

    for source_name, output_name, rejected_name in [
        ("wb_population_raw.csv", "wb_population_clean_wide.csv", "wb_population_rejected.csv"),
        ("wb_gdp_raw.csv", "wb_gdp_clean_wide.csv", "wb_gdp_rejected.csv"),
    ]:
        before, after = _clean_worldbank(source_name, output_name, rejected_name, metadata)
        from .cleaning_utils import log_step

        log_step(
            "remove_aggregates", "Country Code", "empty World Bank Region or reviewed aggregate code",
            len(before) - len(after), len(before), len(after),
        )

    team_mapping_stage()
    review_path = interim / "fuzzy_review.csv"
    if not review_path.exists():
        pd.DataFrame(columns=["team", "candidate", "score", "decision", "reviewer"]).to_csv(
            review_path, index=False, encoding="utf-8"
        )
    clean_dir = interim / "medals_clean"
    clean_dir.mkdir(parents=True, exist_ok=True)
    rejected_frames = []
    raw_rows = 0
    clean_rows = 0
    for parsed_path in parsed_files:
        raw_rows += len(pd.read_csv(parsed_path))
        cleaned, rejected = _clean_medal_file(parsed_path)
        cleaned.to_csv(clean_dir / parsed_path.name, index=False, encoding="utf-8")
        clean_rows += len(cleaned)
        rejected_frames.append(rejected)
    rejected_all = pd.concat(rejected_frames, ignore_index=True, sort=False)
    _write_rejections(
        rejected_all,
        _configured_path("rejected") / "medals_clean_rejected.csv",
    )
    LOGGER.info(
        "Cleaned medals raw=%d final=%d rejected=%d",
        raw_rows, clean_rows, len(rejected_all),
    )
    from .cleaning_figures import make_cleaning_figures

    make_cleaning_figures()


def main() -> None:
    """Run the cleaning stage directly when it is invoked as a module."""
    clean_stage()


if __name__ == "__main__":
    main()
