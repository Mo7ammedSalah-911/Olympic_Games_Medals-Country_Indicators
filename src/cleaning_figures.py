"""Generate R4's missingness and aggregate-removal figures from saved data."""

from typing import Any

import pandas as pd

from .config import PROJECT_ROOT, get
from .integrate import MissingDependencyError
from .logging_setup import get_logger
from .plot_utils import save_box_plot, save_grouped_bar_plot


LOGGER = get_logger("cleaning_figures")


def _read_required(path: str) -> pd.DataFrame:
    """Fail clearly when a figure's source table is unavailable instead of drawing sample data."""
    file_path = PROJECT_ROOT / path
    if not file_path.exists():
        raise MissingDependencyError(f"Cleaning figure input is missing: {file_path}")
    return pd.read_csv(file_path)


def make_cleaning_figures() -> dict[str, Any]:
    """Draw the two R4 figures from actual parsed/cleaned inputs for reproducible comparisons."""
    interim = str(get("paths", "interim"))
    parsed_files = sorted((PROJECT_ROOT / interim / "medals_parsed").glob("games_*.csv"))
    clean_files = sorted((PROJECT_ROOT / interim / "medals_clean").glob("games_*.csv"))
    if not parsed_files or not clean_files:
        raise MissingDependencyError("Figure 1 needs parsed and cleaned per-Games medal files")
    parsed = pd.concat([pd.read_csv(path) for path in parsed_files], ignore_index=True)
    cleaned = pd.concat([pd.read_csv(path) for path in clean_files], ignore_index=True)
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
    )

    figure_year = int(get("figure_games_year"))
    raw_population = _read_required(f"{interim}\\wb_population_raw.csv")
    clean_population = _read_required(f"{interim}\\wb_population_clean_wide.csv")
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
