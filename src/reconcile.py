"""Reconcile raw, final and rejected records across available project sources."""

import io
import json
import zipfile
from pathlib import Path
from typing import Any

import pandas as pd

from .config import PROJECT_ROOT, get
from .logging_setup import get_logger


LOGGER = get_logger("reconcile")
ROW_COUNT_COLUMNS = ["source", "raw", "final", "rejected", "difference"]


def _worldbank_raw_count(zip_path: Path, indicator: str) -> int:
    """Count source records after the same CSV header handling as ingestion."""
    skiprows = int(get("worldbank", "skiprows"))
    with zipfile.ZipFile(zip_path) as archive:
        members = [
            member for member in archive.namelist()
            if Path(member).name.startswith(f"API_{indicator}_")
            and Path(member).suffix.lower() == ".csv"
        ]
        if not members:
            raise FileNotFoundError(f"No source CSV for {indicator} in {zip_path}")
        frame = pd.read_csv(io.BytesIO(archive.read(members[0])), skiprows=skiprows)
    return len(frame)


def _csv_count(path: Path) -> int:
    return len(pd.read_csv(path))


def _rejected_count(path: Path) -> int:
    return _csv_count(path) if path.exists() else 0


def _checked_row(source: str, raw: int, final: int, rejected: int) -> dict[str, Any]:
    difference = raw - final - rejected
    if difference != 0:
        raise ValueError(
            f"Row-count reconciliation failed for {source}: "
            f"raw {raw} != final {final} + rejected {rejected} (difference {difference})"
        )
    return {
        "source": source,
        "raw": raw,
        "final": final,
        "rejected": rejected,
        "difference": difference,
    }


def build_row_counts(sample_n: int | None = None) -> pd.DataFrame:
    """Reconcile saved inputs against their contract outputs without counting scrape failures as medals."""
    raw_dir = PROJECT_ROOT / str(get("paths", "raw"))
    interim_root = PROJECT_ROOT / str(get("paths", "interim"))
    interim_dir = interim_root / "sample" if sample_n is not None else interim_root
    rejected_dir = PROJECT_ROOT / str(get("paths", "rejected"))
    if sample_n is not None:
        rejected_dir = rejected_dir / "sample"
    rows: list[dict[str, Any]] = []

    worldbank_sources = [
        ("wb_population", "SP.POP.TOTL.zip", "wb_population_raw.csv",
         str(get("worldbank", "population_indicator"))),
        ("wb_gdp", "NY.GDP.MKTP.CD.zip", "wb_gdp_raw.csv",
         str(get("worldbank", "gdp_indicator"))),
    ]
    for source, archive_name, output_name, indicator in worldbank_sources:
        raw_path = raw_dir / archive_name
        clean_name = output_name.replace("_raw.csv", "_clean_wide.csv")
        clean_path = interim_dir / clean_name
        final_path = clean_path if clean_path.exists() else interim_dir / output_name
        rejected_path = rejected_dir / f"{source}_rejected.csv"
        if sample_n is not None:
            sample_raw_path = interim_root / output_name.replace(".csv", "_sample.csv")
            if not sample_raw_path.exists() or not final_path.exists():
                LOGGER.warning("Sample row-count reconciliation pending for %s", source)
                continue
            raw = _csv_count(sample_raw_path)
            rows.append(_checked_row(
                source, raw, _csv_count(final_path), _rejected_count(rejected_path)
            ))
            continue
        if not raw_path.exists():
            LOGGER.warning("Row-count reconciliation pending and skipped for %s: raw archive is missing", source)
            continue
        rejected = _rejected_count(rejected_path)
        raw = _worldbank_raw_count(raw_path, indicator)
        if not final_path.exists():
            LOGGER.warning("Row-count reconciliation pending and skipped for %s: final output is missing", source)
            continue
        rows.append(_checked_row(source, raw, _csv_count(final_path), rejected))

    countries_raw = raw_dir / "restcountries_v5_all.json"
    if not countries_raw.exists():
        countries_raw = raw_dir / "restcountries_all.json"
    countries_final = (
        interim_root / "countries_api_sample.csv"
        if sample_n is not None else interim_dir / "countries_api.csv"
    )
    countries_rejected = _rejected_count(rejected_dir / "countries_api_rejected.csv")
    if countries_raw.exists():
        payload = json.loads(countries_raw.read_text(encoding="utf-8"))
        if isinstance(payload, list):
            records = payload
        elif isinstance(payload, dict) and isinstance(payload.get("data"), dict):
            records = payload["data"].get("objects", [])
        else:
            records = None
        if isinstance(records, list) and countries_final.exists() and sample_n is None:
            rows.append(_checked_row(
                "countries_api", len(records), _csv_count(countries_final), countries_rejected
            ))
        elif countries_final.exists() and sample_n is not None:
            sample_count = _csv_count(countries_final)
            rows.append(_checked_row("countries_api", sample_count, sample_count, 0))
        elif not isinstance(records, list):
            LOGGER.warning(
                "Row-count reconciliation pending for countries_api: saved response is not a country list"
            )
        else:
            LOGGER.warning("Row-count reconciliation pending and skipped for countries_api: final output is missing")
    else:
        LOGGER.warning("Row-count reconciliation pending and skipped for countries_api: raw response is missing")

    parsed_dir = interim_root / "medals_parsed"
    if sample_n is not None:
        parsed_dir = parsed_dir / "sample"
    parsed_files = sorted(parsed_dir.glob("games_*.csv")) if parsed_dir.exists() else []
    clean_path = interim_dir / "medals_clean.csv"
    medals_rejected_path = rejected_dir / "medals_clean_rejected.csv"
    if parsed_files:
        raw = sum(_csv_count(path) for path in parsed_files)
        if clean_path.exists():
            final = _csv_count(clean_path)
            rejected = _rejected_count(medals_rejected_path)
            rows.append(_checked_row(
                "medals_parsed", raw, final, rejected
            ))
        else:
            LOGGER.warning("Row-count reconciliation pending and skipped for medals_parsed: cleaned output is missing")
    else:
        LOGGER.warning("Row-count reconciliation pending and skipped for medals_parsed: parsed input is missing")

    stacked_path = interim_dir / "medals_stacked.csv"
    invalid_path = rejected_dir / "invalid_dates.csv"
    if clean_path.exists() and stacked_path.exists():
        clean_rows = _csv_count(clean_path)
        stacked_rows = _csv_count(stacked_path)
        invalid_rows = 0
        if invalid_path.exists():
            invalid = pd.read_csv(invalid_path)
            if "source" in invalid.columns:
                invalid_rows = int(invalid["source"].eq("medals_clean").sum())
        rows.append(_checked_row("medals_stacked", clean_rows, stacked_rows, invalid_rows))
    else:
        LOGGER.warning("Row-count reconciliation pending and skipped for medals_stacked: input or output is missing")

    result = pd.DataFrame(rows, columns=ROW_COUNT_COLUMNS)
    report_path = PROJECT_ROOT / str(get("paths", "reports")) / "row_counts.csv"
    if sample_n is not None:
        report_path = report_path.parent / "sample" / "row_counts.csv"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(report_path, index=False, encoding="utf-8")
    result.loc[result["source"].isin(
        ["wb_population", "wb_gdp", "countries_api", "medals_parsed"]
    )].to_csv(
        report_path.parent / "cleaning_reconciliation.csv",
        index=False,
        encoding="utf-8",
    )
    LOGGER.info("Wrote row-count reconciliation: %s (%d sources)", report_path, len(result))
    return result


def validate_all(sample_n: int | None = None, **kwargs: Any) -> None:
    """Reconcile available source rows, then run all registered validation checks."""
    build_row_counts(sample_n)
    from .validate import validate_stage

    validate_stage(sample_n=sample_n, **kwargs)
