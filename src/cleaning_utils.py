"""Cleaning utilities placeholder for R4."""
from __future__ import annotations
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import pandas as pd
from .config import PROJECT_ROOT, get
from .logging_setup import get_logger

LOGGER = get_logger("cleaning")

# Course pack schema: step, column, rule, rows_affected, before/after example.
CHANGELOG_COLUMNS = [
    "step", "column", "rule", "rows_affected", "before_example", "after_example",
]
REJECT_REASON = "reject_reason"


def get_project_path(key: str) -> Path:
    """Resolve a configured path section (``reports``, ``rejected``, ...) under the project root."""
    return PROJECT_ROOT / str(get("paths", key))


# Sample runs redirect the changelog below ``reports/sample`` so a sample run never
# writes into the production reports folder. ``None`` means the production path.
_CHANGELOG_OVERRIDE: Path | None = None


def set_changelog_path(path: Path | None) -> None:
    """Point the cleaning changelog at another file, or back at the production one."""
    global _CHANGELOG_OVERRIDE
    _CHANGELOG_OVERRIDE = Path(path) if path is not None else None


def changelog_path() -> Path:
    if _CHANGELOG_OVERRIDE is not None:
        return _CHANGELOG_OVERRIDE
    return get_project_path("reports") / "cleaning_changelog.csv"


def rejected_path(source: str, rejected_dir: Path | None = None) -> Path:
   
    folder = rejected_dir or PROJECT_ROOT / str(get("paths", "rejected"))
    return Path(folder) / f"{source}_rejected.csv"


def reset_changelog(path: Path | None = None) -> Path:
    
    target = Path(path) if path else changelog_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(columns=CHANGELOG_COLUMNS).to_csv(target, index=False, encoding="utf-8")
    return target


def reset_rejected(source: str, rejected_dir: Path | None = None) -> None:
    """Clear a reject file for a new run but keep it, header included.

    The pack requires that rejected rows are never deleted. Truncating to the header keeps an
    empty reject file as evidence that nothing was dropped this run, and keeps the folder
    stable between runs.
    """
    target = rejected_path(source, rejected_dir)
    if not target.exists():
        return
    try:
        header = pd.read_csv(target, nrows=0)
        header.to_csv(target, index=False, encoding="utf-8")
    except (pd.errors.EmptyDataError, OSError):
        target.write_text("", encoding="utf-8")


def example(value: Any, fallback: str = "<empty>") -> str:
    """Render one real cell value for the change log so an example is never invented."""
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return fallback
    text = str(value).strip()
    return text if text else fallback


def log_step(step: str, column: str, rule: str, rows_affected: int,
             before_example: Any, after_example: Any, path: Path | None = None) -> None:
    """Record one cleaning rule with a real before/after example from the data."""
    target = Path(path) if path else changelog_path()
    if not target.exists():
        reset_changelog(target)
    row = pd.DataFrame([{
        "step": step,
        "column": column,
        "rule": rule,
        "rows_affected": int(rows_affected),
        "before_example": example(before_example),
        "after_example": example(after_example),
    }], columns=CHANGELOG_COLUMNS)
    # One row per (step, column, rule): a repeated run updates the evidence instead of
    # appending a duplicate line, so the changelog stays readable at the defense.
    existing = pd.read_csv(target, dtype="object", keep_default_na=False)
    if not existing.empty:
        same = (existing["step"].astype("string").eq(step)
                & existing["column"].astype("string").eq(column)
                & existing["rule"].astype("string").eq(rule))
        existing = existing.loc[~same]
    combined = pd.concat([existing, row], ignore_index=True)
    combined.to_csv(target, index=False, encoding="utf-8")
    LOGGER.info("changelog step=%s column=%s rule=%s rows=%d before=%s after=%s",
                step, column, rule, rows_affected, row.loc[0, "before_example"],
                row.loc[0, "after_example"])


def reject_rows(df: pd.DataFrame, reason: str, source: str,
                rejected_dir: Path | None = None) -> int:
    
    if not reason or not str(reason).strip():
        raise ValueError("reject_rows needs a non-empty reason")
    if df.empty:
        return 0
    target = rejected_path(source, rejected_dir)
    target.parent.mkdir(parents=True, exist_ok=True)
    out = df.copy()
    out[REJECT_REASON] = reason
    if target.exists():
        existing = pd.read_csv(target, nrows=0)
        out = out.reindex(columns=list(existing.columns))
    out.to_csv(target, mode="a", header=not target.exists(), index=False, encoding="utf-8")
    LOGGER.info("rejected %d rows from %s: %s", len(out), source, reason)
    return len(out)


def normalize_text(value: Any) -> Any:

    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return pd.NA
    text = unicodedata.normalize("NFC", str(value)).replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return pd.NA if text == "" else text


def normalize_text_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    out = df.copy()
    for column in columns:
        if column in out.columns:
            out[column] = out[column].map(normalize_text).astype("object")
    return out


def validate_required_columns(df: pd.DataFrame, required_columns: list[str]) -> None:
    missing = [column for column in required_columns if column not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")


def missing_share(df: pd.DataFrame, columns: list[str] | None = None) -> pd.Series:
    cols = columns if columns is not None else list(df.columns)
    return (df[cols].isna().mean() * 100).round(2)


def quality_report(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "column": df.columns,
        "missing_values": [int(df[c].isna().sum()) for c in df.columns],
        "missing_percent": [round(float(df[c].isna().mean() * 100), 2) for c in df.columns],
        "data_type": [str(df[c].dtype) for c in df.columns],
        "unique_values": [int(df[c].nunique(dropna=True)) for c in df.columns],
    })





