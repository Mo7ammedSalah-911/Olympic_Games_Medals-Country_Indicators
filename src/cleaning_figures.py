"""Generate R4's missingness and aggregate-removal figures from saved data."""

from pathlib import Path
from typing import Any

import pandas as pd

from .config import PROJECT_ROOT, get
from .integrate import MissingDependencyError
from .logging_setup import get_logger
from .plot_utils import save_box_plot, save_grouped_bar_plot


LOGGER = get_logger("cleaning_figures")


def _read_required(path: Path) -> pd.DataFrame:
    """Fail clearly when a figure's source table is unavailable instead of drawing sample data."""
    if not path.exists():
        raise MissingDependencyError(f"Cleaning figure input is missing: {path}")
    return pd.read_csv(path)


def make_cleaning_figures(sample_n: int | None = None) -> dict[str, Any]:
    """Draw the two R4 figures from actual parsed/cleaned inputs for reproducible comparisons."""
    interim = PROJECT_ROOT / str(get("paths", "interim"))
    output_dir = PROJECT_ROOT / str(get("paths", "figures"))
    if sample_n is not None:
        parsed_dir = interim / "medals_parsed" / "sample"
        interim = interim / "sample"
        output_dir = PROJECT_ROOT / str(get("paths", "reports")) / "sample" / "figures"
    else:
        parsed_dir = interim / "medals_parsed"
    parsed_files = sorted(parsed_dir.glob("games_*.csv"))
    clean_path = interim / "medals_clean.csv"
    if not parsed_files or not clean_path.exists():
        raise MissingDependencyError("Figure 1 needs parsed and cleaned medal tables")
    parsed = pd.concat([pd.read_csv(path) for path in parsed_files], ignore_index=True)
    cleaned = pd.read_csv(clean_path)
    shared = [
        column for column in ["games_year", "rank_raw", "gold", "silver", "bronze", "total_raw", "host_flag"]
        if column in parsed.columns and column in cleaned.columns
    ]
    missingness = pd.DataFrame({
        "column": shared,
        "before": [float(parsed[column].isna().mean() * 100) for column in shared],
        "after": [float(cleaned[column].isna().mean() * 100) for column in shared],
    }).sort_values(["before", "after"], ascending=False, kind="stable")
    missing_path, _ = save_grouped_bar_plot(
        missingness, "column", "figure_1_missingness_before_after.png",
        "Missing values before and after cleaning",
        "Share of missing values (%)", "Medal-table column",
        sort_by="before",
        ascending=True,
        output_dir=output_dir,
    )

    figure_year = int(get("figure_games_year"))
    raw_population_path = PROJECT_ROOT / str(get("paths", "interim")) / "wb_population_raw.csv"
    if sample_n is not None:
        raw_population_path = raw_population_path.with_name("wb_population_raw_sample.csv")
    raw_population = _read_required(raw_population_path)
    clean_population = _read_required(interim / "wb_population_clean_wide.csv")
    year_column = str(figure_year)
    if year_column not in raw_population or year_column not in clean_population:
        raise KeyError(f"Population tables do not contain configured year {figure_year}")
    values = pd.DataFrame({
        "Before aggregate removal": pd.to_numeric(raw_population[year_column], errors="coerce"),
        "After aggregate removal": pd.to_numeric(clean_population[year_column], errors="coerce"),
    })
    values = values.dropna(how="all")
    population_path, plotted = save_box_plot(
        values,
        "figure_2_population_before_after.png",
        f"Population before and after aggregate removal ({figure_year})",
        "Cleaning stage",
        "Population (people)",
        output_dir=output_dir,
    )
    result = {
        "figure_1_path": missing_path,
        "figure_1_columns": len(missingness),
        "figure_1_before_missing_percent": float(missingness["before"].mean()) if len(missingness) else 0.0,
        "figure_1_after_missing_percent": float(missingness["after"].mean()) if len(missingness) else 0.0,
        "figure_2_path": population_path,
        "figure_2_before_rows": int(values["Before aggregate removal"].notna().sum()),
        "figure_2_after_rows": int(values["After aggregate removal"].notna().sum()),
        "figure_2_year": figure_year,
        "figure_2_groups": len(plotted.columns),
    }
    LOGGER.info(
        "Generated cleaning figures: missingness columns=%d; population before=%d after=%d",
        result["figure_1_columns"], result["figure_2_before_rows"], result["figure_2_after_rows"],
    )
    return result
