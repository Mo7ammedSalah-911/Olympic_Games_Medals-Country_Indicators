"""Calculate country-level Olympic efficiency metrics and rank them within each Games."""

from pathlib import Path

import pandas as pd

from .config import PROJECT_ROOT, get
from .integrate import MissingDependencyError
from .logging_setup import get_logger


LOGGER = get_logger("analysis")
RANKING_COLUMNS = [
    "country_code", "name_common", "games_year", "total_calc",
    "medals_per_million", "medals_per_billion_gdp", "rank",
]


def calculate_efficiency_metrics(
    frame: pd.DataFrame,
    population_scale: float | None = None,
    gdp_scale: float | None = None,
) -> pd.DataFrame:
    """Keep undefined ratios as NaN because missing or zero denominators are not zero efficiency."""
    result = frame.copy()
    population_scale = population_scale or float(get("analysis", "population_per_million"))
    gdp_scale = gdp_scale or float(get("analysis", "gdp_per_billion"))
    for column in ["total_calc", "population", "gdp_usd"]:
        if column not in result.columns:
            raise KeyError(f"Efficiency input is missing {column}")
        result[column] = pd.to_numeric(result[column], errors="coerce")

    population_ok = result["population"].notna() & (result["population"] > 0)
    gdp_ok = result["gdp_usd"].notna() & (result["gdp_usd"] > 0)
    result["medals_per_million"] = pd.Series(float("nan"), index=result.index, dtype="float64")
    result["medals_per_billion_gdp"] = pd.Series(float("nan"), index=result.index, dtype="float64")
    result.loc[population_ok, "medals_per_million"] = (
        result.loc[population_ok, "total_calc"]
        / (result.loc[population_ok, "population"] / population_scale)
    )
    result.loc[gdp_ok, "medals_per_billion_gdp"] = (
        result.loc[gdp_ok, "total_calc"]
        / (result.loc[gdp_ok, "gdp_usd"] / gdp_scale)
    )
    return result


def build_efficiency_ranking(
    final: pd.DataFrame,
    min_population: int | None = None,
) -> tuple[pd.DataFrame, int]:
    """Sum teams mapped to one country before division so historical Germany is not fragmented."""
    required = {
        "country_code", "name_common", "games_year", "total_calc", "population", "gdp_usd"
    }
    missing = required.difference(final.columns)
    if missing:
        raise KeyError(f"Integrated medals are missing columns: {sorted(missing)}")
    excluded_rows = int(final["country_code"].isna().sum())
    LOGGER.info("Excluding %d medal rows without country_code from ranking", excluded_rows)
    known = final.loc[final["country_code"].notna()].copy()
    for column in ["games_year", "total_calc", "population", "gdp_usd"]:
        known[column] = pd.to_numeric(known[column], errors="coerce")
    grouped = known.groupby(
        ["games_year", "country_code"], as_index=False, dropna=False
    ).agg(
        name_common=("name_common", "first"),
        total_calc=("total_calc", "sum"),
        population=("population", "first"),
        gdp_usd=("gdp_usd", "first"),
    )
    metrics = calculate_efficiency_metrics(grouped)
    threshold = (
        int(get("thresholds", "min_population_for_ranking"))
        if min_population is None else int(min_population)
    )
    eligible = metrics["population"].notna() & (metrics["population"] >= threshold)
    metrics = metrics.loc[eligible].copy()
    metrics["rank"] = metrics.groupby("games_year")["medals_per_million"].rank(
        method="min", ascending=False
    )
    metrics["rank"] = metrics["rank"].astype("Int64")
    metrics = metrics[RANKING_COLUMNS].sort_values(
        ["games_year", "rank", "country_code"], na_position="last", kind="stable"
    ).reset_index(drop=True)
    return metrics, excluded_rows


def _update_decisions(min_population: int, excluded_rows: int, sample_n: int | None = None) -> None:
    """Record the chosen ranking scope with values taken from config and the input table."""
    path = PROJECT_ROOT / str(get("paths", "reports")) / "decisions.md"
    if sample_n is not None:
        path = path.parent / "sample" / "decisions.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    section = [
        "## R5",
        "",
        f"- Rankings are per Games year and sum all teams with the same country code before calculating rates.",
        f"- Countries with population below {min_population:,} are omitted so very small populations do not dominate the per-million ranking.",
        f"- {excluded_rows} medal rows without a country code are excluded and logged; missing and non-positive denominators produce NaN ratios.",
        "- Rates use `total_calc`; historical Games use the `held_year` indicator match.",
        "",
    ]
    start = next((i for i, line in enumerate(existing) if line.strip() == "## R5"), None)
    if start is None:
        existing.extend(section)
    else:
        end = next(
            (i for i in range(start + 1, len(existing)) if existing[i].startswith("## ")),
            len(existing),
        )
        existing[start:end] = section
    path.write_text("\n".join(existing).rstrip() + "\n", encoding="utf-8")


def analysis_stage(sample_n: int | None = None, **_: object) -> None:
    """Build the country-level ranking from the integrated table, never from medal team rows alone."""
    final_dir = PROJECT_ROOT / str(get("paths", "final"))
    if sample_n is not None:
        final_dir = final_dir / "sample"
    source = final_dir / "medals_by_games_team.csv"
    if not source.exists():
        raise MissingDependencyError(f"Integrated medals are missing: {source}")
    final = pd.read_csv(source)
    ranking, excluded_rows = build_efficiency_ranking(final)
    output = final_dir / "efficiency_ranking.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    ranking.to_csv(output, index=False, encoding="utf-8")
    _update_decisions(int(get("thresholds", "min_population_for_ranking")), excluded_rows, sample_n)
    LOGGER.info("Wrote efficiency ranking: %d rows to %s", len(ranking), output)


def main() -> None:
    """Run analysis directly when invoked as a module."""
    analysis_stage()


if __name__ == "__main__":
    main()
