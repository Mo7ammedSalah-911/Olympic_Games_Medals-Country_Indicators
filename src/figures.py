"""Generate all six pipeline figures and derive their notes from the saved data."""

import json
from pathlib import Path
from typing import Any

import pandas as pd

from .config import PROJECT_ROOT, get
from .integrate import MissingDependencyError
from .logging_setup import get_logger
from .plot_utils import save_bar_plot, save_scatter_plot


LOGGER = get_logger("figures")


def _configured_path(section: str, filename: str, sample_n: int | None = None) -> Path:
    """Resolve data paths from config so figure generation uses the same pipeline outputs."""
    path = PROJECT_ROOT / str(get("paths", section))
    if sample_n is not None and section == "interim":
        path = path / "sample"
    return path / filename


def _read_required(path: Path) -> pd.DataFrame:
    """Require real pipeline inputs so missing upstream data is visible to the caller."""
    if not path.exists():
        raise MissingDependencyError(f"Figure input is missing: {path}")
    return pd.read_csv(path)


def _missingness_summary() -> tuple[int, float, float]:
    """Compare missing-value shares on fields present in both parsed and cleaned medal tables."""
    interim = PROJECT_ROOT / str(get("paths", "interim"))
    parsed_files = sorted((interim / "medals_parsed").glob("games_*.csv"))
    clean_path = interim / "medals_clean.csv"
    if not parsed_files or not clean_path.exists():
        raise MissingDependencyError("Figure 1 needs parsed and cleaned medal tables")
    parsed = pd.concat([pd.read_csv(path) for path in parsed_files], ignore_index=True)
    clean = pd.read_csv(clean_path)
    columns = [
        column for column in ["games_year", "rank_raw", "gold", "silver", "bronze", "total_raw", "host_flag"]
        if column in parsed and column in clean
    ]
    before = [float(parsed[column].isna().mean() * 100) for column in columns]
    after = [float(clean[column].isna().mean() * 100) for column in columns]
    return len(columns), sum(before) / len(before) if before else 0.0, sum(after) / len(after) if after else 0.0


def _make_egypt_figure(final_dir: Path, output_dir: Path) -> dict[str, Any]:
    """Aggregate mapped Egypt team rows per Games so each bar represents one event."""
    egypt = _read_required(final_dir / "egypt_case_study.csv")
    medals = egypt.groupby("games_year", as_index=False).agg(total_calc=("total_calc", "sum"))
    save_bar_plot(
        medals,
        "games_year",
        "total_calc",
        "figure_4_egypt_medals.png",
        "Egypt medals in the Summer Games where Egypt won at least one medal",
        "Games year (year)",
        "Total medals (count)",
        sort_by="games_year",
        output_dir=output_dir,
    )
    return {
        "games": len(medals),
        "medals": int(medals["total_calc"].sum()),
        "first_year": int(medals["games_year"].min()) if len(medals) else None,
        "last_year": int(medals["games_year"].max()) if len(medals) else None,
        "uar_included": bool(
            egypt["team_original"].astype(str).str.contains("Arab Republic", case=False).any()
        ) if "team_original" in egypt else False,
    }


def _make_gdp_figure(final_dir: Path, games_year: int, output_dir: Path) -> dict[str, Any]:
    """Sum team medals by country before plotting against the same held-year GDP value."""
    final = _read_required(final_dir / "medals_by_games_team.csv")
    year = pd.to_numeric(final["games_year"], errors="coerce")
    games = final.loc[year.eq(games_year) & final["country_code"].notna()].copy()
    if games.empty:
        raise MissingDependencyError(f"No mapped medal rows for configured Games year {games_year}")
    games["total_calc"] = pd.to_numeric(games["total_calc"], errors="coerce")
    games["gdp_usd"] = pd.to_numeric(games["gdp_usd"], errors="coerce")
    by_country = games.groupby("country_code", as_index=False).agg(
        name_common=("name_common", "first"),
        total_calc=("total_calc", "sum"),
        gdp_usd=("gdp_usd", "first"),
    )
    path, plotted_rows, dropped_rows = save_scatter_plot(
        by_country,
        "gdp_usd",
        "total_calc",
        "figure_5_medals_vs_gdp.png",
        f"Medals and GDP at the {games_year} Summer Olympics",
        "GDP (current US$; log scale)",
        "Medals (count; log scale)",
        log_x=True,
        log_y=True,
        label_column="name_common",
        label_top_n=5,
        output_dir=output_dir,
    )
    return {
        "path": path,
        "plotted_rows": plotted_rows,
        "dropped_rows": dropped_rows,
        "countries": len(by_country),
    }


def _make_efficiency_figure(final_dir: Path, games_year: int, output_dir: Path) -> dict[str, Any]:
    """Show the top configured number of eligible countries in descending per-million order."""
    ranking_path = final_dir / "efficiency_ranking.csv"
    ranking = _read_required(ranking_path)
    ranking["games_year"] = pd.to_numeric(ranking["games_year"], errors="coerce")
    selected = ranking.loc[
        ranking["games_year"].eq(games_year) & ranking["medals_per_million"].notna()
    ].copy()
    top_n = int(get("analysis", "ranking_top_n"))
    top = selected.sort_values("medals_per_million", ascending=False, kind="stable").head(top_n)
    if len(top) != top_n:
        raise MissingDependencyError(
            f"Expected {top_n} eligible countries for Games year {games_year}, found {len(top)}"
        )
    save_bar_plot(
        top,
        "name_common",
        "medals_per_million",
        "figure_6_top15_medals_per_million.png",
        f"Top {top_n} countries by medals per million people ({games_year})",
        "Medals per million people (count)",
        "Country",
        horizontal=True,
        ascending=True,
        output_dir=output_dir,
    )
    first = top.sort_values("medals_per_million", ascending=False, kind="stable").iloc[0]
    return {
        "top_n": len(top),
        "top_country": first["name_common"],
        "top_value": float(first["medals_per_million"]),
    }


def _read_merge_log() -> list[dict[str, Any]]:
    """Read R2's actual merge evidence so Figure 3 never uses manually entered counts."""
    path = _configured_path("interim", "merge_log.json")
    if not path.exists():
        raise MissingDependencyError(f"Integration merge log is missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _sample_safe(func, *args, **kwargs) -> dict[str, Any]:
    """Run a figure, or record that the sample slice has no rows for it instead of failing."""
    try:
        return func(*args, **kwargs)
    except (MissingDependencyError, TypeError, ValueError) as error:
        LOGGER.warning("Sample run: skipped %s (%s)", func.__name__, error)
        return {"skipped": f"{func.__name__} had no plottable rows in the sample slice ({error})"}


def _finding(entry: dict[str, Any], builder) -> str:
    """Render a finding, or say the figure was skipped, so sample notes stay honest."""
    if entry.get("skipped"):
        return f"Skipped in this sample run: {entry['skipped']}"
    return builder(entry)


def write_visualization_notes(
    cleaning: dict[str, Any],
    merge_log: list[dict[str, Any]],
    egypt: dict[str, Any],
    gdp: dict[str, Any],
    efficiency: dict[str, Any],
    output_path: Path | None = None,
) -> Path:
    """Generate short figure findings from measured dataframe values rather than typed results."""
    main = next(
        (entry for entry in merge_log if entry["name"] == "medals_stacked_x_countries_api"),
        merge_log[0] if merge_log else None,
    )
    if main is None:
        raise ValueError("No merge entries are available for visualization notes")
    lines = [
        "# Visualization Notes",
        "",
        "## Figure 1: Missing values before and after cleaning",
        "",
        f"Across {cleaning['figure_1_columns']} World Bank cell groups, mean missingness changed from "
        f"{cleaning['figure_1_before_missing_percent']:.2f}% before cleaning to "
        f"{cleaning['figure_1_after_missing_percent']:.2f}% after cleaning.",
        "",
        "## Figure 2: Population before and after aggregate removal",
        "",
        f"For {cleaning['figure_2_year']}, the raw population series has "
        f"{cleaning['figure_2_before_rows']} values and the cleaned series has "
        f"{cleaning['figure_2_after_rows']} values after aggregate removal.",
        "",
        "## Figure 3: Main merge outcomes",
        "",
        f"The medals-to-countries merge preserved {main['rows_after']} medal rows: "
        f"{main['matched_rows']} matched, {main['left_only_rows']} were left-only, and "
        f"{main['right_only_rows']} were right-only.",
        "",
        "## Figure 4: Egypt medals",
        "",
        _finding(
            egypt,
            lambda entry: (
                f"Egypt has {entry['medals']} mapped medals across {entry['games']} Games "
                f"({entry['first_year']}–{entry['last_year']}). The chart shows only the Games where "
                f"Egypt won at least one medal: a source that proves Egyptian participation with zero "
                f"medals is not part of this dataset, so those Games are not drawn; "
                + (
                    "1960 United Arab Republic is included through the configured historical-to-current mapping."
                    if entry["uar_included"]
                    else "1960 United Arab Republic is not included because its mapping is still unresolved."
                )
            ),
        ),
        "",
        "## Figure 5: Medals versus GDP",
        "",
        _finding(
            gdp,
            lambda entry: (
                f"The log-log scatter plots {entry['plotted_rows']} country rows and excludes "
                f"{entry['dropped_rows']} with missing, zero, negative or non-finite GDP/medal values."
            ),
        ),
        "",
        "## Figure 6: Medals per million",
        "",
        _finding(
            efficiency,
            lambda entry: (
                f"The selected Games' top country is {entry['top_country']} at "
                f"{entry['top_value']:.3f} medals per million people; {entry['top_n']} eligible countries are shown."
            ),
        ),
        "",
    ]
    path = output_path or (PROJECT_ROOT / str(get("paths", "reports")) / "visualization_notes.md")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def make_all_figures(sample_n: int | None = None, **_: object) -> None:
    """Regenerate R4, R2 and R5 figures when their saved upstream datasets are available."""
    final_dir = PROJECT_ROOT / str(get("paths", "final"))
    output_dir = PROJECT_ROOT / str(get("paths", "figures"))
    notes_path = PROJECT_ROOT / str(get("paths", "reports")) / "visualization_notes.md"
    if sample_n is not None:
        final_dir = final_dir / "sample"
        output_dir = PROJECT_ROOT / str(get("paths", "reports")) / "sample" / "figures"
        notes_path = PROJECT_ROOT / str(get("paths", "reports")) / "sample" / "visualization_notes.md"
    from .cleaning_figures import make_cleaning_figures

    cleaning = make_cleaning_figures(sample_n)
    merge_path = _configured_path("interim", "merge_log.json", sample_n)
    if not merge_path.exists():
        raise MissingDependencyError(f"Integration merge log is missing: {merge_path}")
    merge_log = json.loads(merge_path.read_text(encoding="utf-8"))
    merge_figure = output_dir / "figure_3_merge_counts.png"
    if not merge_figure.exists():
        from .integration_report import write_figure_3

        write_figure_3(merge_log, merge_figure)
    games_year = int(get("figure_games_year"))
    if sample_n is not None:
        egypt = _sample_safe(_make_egypt_figure, final_dir, output_dir)
        gdp = _sample_safe(_make_gdp_figure, final_dir, games_year, output_dir)
        efficiency = _sample_safe(_make_efficiency_figure, final_dir, games_year, output_dir)
    else:
        egypt = _make_egypt_figure(final_dir, output_dir)
        gdp = _make_gdp_figure(final_dir, games_year, output_dir)
        efficiency = _make_efficiency_figure(final_dir, games_year, output_dir)
    notes_path = write_visualization_notes(
        cleaning, merge_log, egypt, gdp, efficiency, output_path=notes_path
    )
    LOGGER.info("Generated all six project figures and notes at %s", notes_path)


def main() -> None:
    """Run all project figures directly when invoked as a module."""
    make_all_figures()


if __name__ == "__main__":
    main()
