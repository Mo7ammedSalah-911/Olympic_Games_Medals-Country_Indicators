"""Clean medal and World Bank inputs while preserving rejected rows for reconciliation."""

from pathlib import Path
from typing import Any

import pandas as pd

from .config import PROJECT_ROOT, get
from .integrate import MissingDependencyError
from .logging_setup import get_logger
from .team_mapping import apply_team_mapping, team_mapping_stage


LOGGER = get_logger("clean")
CLEAN_COLUMNS = [
    "games_year", "team_original", "team_clean", "country_code", "mapping_type",
    "rank_raw", "rank_clean", "gold", "silver", "bronze", "total_raw", "host_flag",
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
    source_dir: Path,
    output_dir: Path,
    rejected_dir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Remove only metadata-identified aggregates and retain all other source rows."""
    source_path = source_dir / source_name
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

    output_dir.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(output_dir / output_name, index=False, encoding="utf-8")
    _write_rejections(rejected, rejected_dir / rejected_name)
    LOGGER.info(
        "%s shape before=%s after aggregate removal=%s rejected=%d",
        source_name, frame.shape, cleaned.shape, len(rejected),
    )
    return frame, cleaned


def clean_rank_values(values: pd.Series) -> pd.Series:
    """Keep numeric ranks, map blank tie rows to the previous rank, and ignore other text."""
    result: list[object] = []
    previous_rank: int | None = None
    for value in values:
        text = "" if pd.isna(value) else str(value).strip()
        numeric = pd.to_numeric(text, errors="coerce")
        if pd.notna(numeric) and float(numeric).is_integer():
            previous_rank = int(numeric)
            result.append(previous_rank)
        elif not text:
            result.append(previous_rank if previous_rank is not None else pd.NA)
        else:
            result.append(pd.NA)
    return pd.Series(result, index=values.index, dtype="Int64")


def _clean_medal_file(path: Path, mapping: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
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
    accepted["rank_clean"] = clean_rank_values(accepted["rank_raw"])
    accepted = apply_team_mapping(accepted, mapping)
    if accepted["mapping_type"].isna().any():
        raise CleaningError(f"team_mapping.csv does not cover every team in {path.name}")

    duplicate = accepted.duplicated(["games_year", "team_original"], keep="first")
    if duplicate.any():
        duplicate_rows = accepted.loc[duplicate].copy()
        duplicate_rows["reject_reason"] = "duplicate Games/team; first source row retained"
        rejected = pd.concat([rejected, duplicate_rows], ignore_index=True, sort=False)
        accepted = accepted.loc[~duplicate].copy()
    return accepted[CLEAN_COLUMNS], rejected


def clean_stage(sample_n: int | None = None, **_: Any) -> None:
    """Create cleaned wide tables and one all-Games medal table for downstream stages."""
    source_interim = _configured_path("interim")
    interim = source_interim / "sample" if sample_n is not None else source_interim
    reports = _configured_path("reports") / "sample" if sample_n is not None else _configured_path("reports")
    rejected_dir = _configured_path("rejected") / "sample" if sample_n is not None else _configured_path("rejected")
    parsed_dir = source_interim / "medals_parsed"
    if sample_n is not None:
        parsed_dir = parsed_dir / "sample"
    crosswalk_path = source_interim / "country_crosswalk.csv"
    if sample_n is not None:
        crosswalk_path = source_interim / "country_crosswalk_sample.csv"
    if not crosswalk_path.exists():
        raise MissingDependencyError(
            f"Country crosswalk is missing: {crosswalk_path}. "
            "Run `python -m src.pipeline --download --stage ingest` with network access."
        )
    parsed_files = sorted(parsed_dir.glob("games_*.csv")) if parsed_dir.exists() else []
    if not parsed_files:
        raise MissingDependencyError(f"No parsed Games inputs found in {parsed_dir}")
    metadata_path = source_interim / "wb_country_metadata.csv"
    if not metadata_path.exists():
        raise MissingDependencyError(f"World Bank country metadata is missing: {metadata_path}")
    metadata = pd.read_csv(metadata_path)

    for source_name, output_name, rejected_name in [
        ("wb_population_raw.csv", "wb_population_clean_wide.csv", "wb_population_rejected.csv"),
        ("wb_gdp_raw.csv", "wb_gdp_clean_wide.csv", "wb_gdp_rejected.csv"),
    ]:
        input_name = source_name
        if sample_n is not None:
            input_name = source_name.replace("_raw.csv", "_raw_sample.csv")
        before, after = _clean_worldbank(
            input_name, output_name, rejected_name, metadata,
            source_interim, interim, rejected_dir,
        )
        from .cleaning_utils import log_step
        log_step(
            "remove_aggregates", "Country Code",
            f"{source_name}: empty World Bank Region or reviewed aggregate code",
            len(before) - len(after), len(before), len(after), reports_dir=reports,
        )

    parsed = pd.concat(
        [pd.read_csv(path, dtype={"noc_code": "string"}) for path in parsed_files],
        ignore_index=True,
    )
    mapping = team_mapping_stage(parsed, interim, crosswalk_path)
    rejected_frames: list[pd.DataFrame] = []
    clean_frames: list[pd.DataFrame] = []
    raw_rows = len(parsed)
    for parsed_path in parsed_files:
        cleaned, rejected = _clean_medal_file(parsed_path, mapping)
        clean_frames.append(cleaned)
        rejected_frames.append(rejected)
    cleaned_all = pd.concat(clean_frames, ignore_index=True)
    rejected_all = pd.concat(rejected_frames, ignore_index=True, sort=False)
    clean_path = interim / "medals_clean.csv"
    cleaned_all.to_csv(clean_path, index=False, encoding="utf-8")
    _write_rejections(
        rejected_all,
        rejected_dir / "medals_clean_rejected.csv",
    )
    if len(cleaned_all) + len(rejected_all) != raw_rows:
        raise CleaningError(
            f"Medal cleaning does not reconcile: raw={raw_rows}, "
            f"clean={len(cleaned_all)}, rejected={len(rejected_all)}"
        )
    LOGGER.info(
        "Cleaned medals raw=%d final=%d rejected=%d output=%s",
        raw_rows, len(cleaned_all), len(rejected_all), clean_path,
    )
    from .cleaning_figures import make_cleaning_figures

    make_cleaning_figures(sample_n)


def main() -> None:
    """Run the cleaning stage directly when it is invoked as a module."""
    clean_stage()


if __name__ == "__main__":
    main()
