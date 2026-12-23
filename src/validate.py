"""Registry-driven checks for the exact table contracts in the project plan."""

from dataclasses import dataclass
from typing import Callable

import pandas as pd

from .config import PROJECT_ROOT, get
from .logging_setup import get_logger


LOGGER = get_logger("validate")
CHECKS: list[tuple[str, Callable[[dict[str, pd.DataFrame]], pd.DataFrame]]] = []
VALIDATION_SAMPLE_N: int | None = None


@dataclass
class CheckResult:
    """Keep the per-check status and failing-row count together for reports and callers."""

    name: str
    passed: bool
    failing_rows: int
    detail: str


def register_check(name: str) -> Callable:
    """Register checks once so the report and tests exercise the same validation rules."""
    def decorator(function: Callable) -> Callable:
        CHECKS.append((name, function))
        return function
    return decorator


def _missing(data: dict[str, pd.DataFrame], key: str) -> bool:
    """Make absent stage outputs explicit instead of validating a different file by accident."""
    return key not in data


def _write_failures(name: str, failures: pd.DataFrame) -> None:
    """Persist every check's rejected rows, including empty tables for passing checks."""
    rejected = PROJECT_ROOT / str(get("paths", "rejected"))
    if VALIDATION_SAMPLE_N is not None:
        rejected = rejected / "sample"
    rejected.mkdir(parents=True, exist_ok=True)
    safe_name = name.replace(" ", "_")
    failures.to_csv(rejected / f"validation_{safe_name}.csv", index=False, encoding="utf-8")


@register_check("total_raw")
def check_total_raw(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Compare scraped totals against computed medal sums on the stacked contract table."""
    if _missing(data, "medals"):
        raise KeyError("medals_stacked")
    frame = data["medals"]
    required = {"gold", "silver", "bronze", "total_raw"}
    if not required.issubset(frame.columns):
        raise KeyError("medals_stacked missing medal count columns")
    raw = pd.to_numeric(frame["total_raw"], errors="coerce")
    calculated = sum(pd.to_numeric(frame[column], errors="coerce") for column in ["gold", "silver", "bronze"])
    return frame.loc[raw.isna() | calculated.isna() | raw.ne(calculated)]


@register_check("no_negative_medals")
def check_no_negative(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Reject any stacked medal record containing a negative medal count."""
    if _missing(data, "medals"):
        raise KeyError("medals_stacked")
    frame = data["medals"]
    columns = [column for column in ("gold", "silver", "bronze", "total_raw") if column in frame.columns]
    if not columns:
        raise KeyError("medals_stacked missing medal count columns")
    numeric = frame[columns].apply(pd.to_numeric, errors="coerce")
    return frame.loc[numeric.lt(0).any(axis=1)]


@register_check("medal_team_unique")
def check_team_unique(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Require one cleaned team row per Games so stacked totals are not duplicated."""
    if _missing(data, "medals"):
        raise KeyError("medals_stacked")
    frame = data["medals"]
    team_column = next(
        (column for column in ["team_original", "team_clean"] if column in frame.columns),
        None,
    )
    if "games_year" not in frame or team_column is None:
        raise KeyError("medals_stacked missing games_year/team_original or team_clean")
    return frame.loc[frame.duplicated(["games_year", team_column], keep=False)]


@register_check("games_year_status")
def check_games_index(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Require each stacked medal year to match an event marked held in games_index."""
    if _missing(data, "medals") or _missing(data, "games_index"):
        raise KeyError("medals_stacked or games_index")
    medals = data["medals"]
    index = data["games_index"]
    if "games_year" not in medals or not {"games_year", "status"}.issubset(index.columns):
        raise KeyError("required games_year/status columns missing")
    held_years = pd.to_numeric(
        index.loc[index["status"].eq("held"), "games_year"], errors="coerce"
    ).dropna()
    medal_years = pd.to_numeric(medals["games_year"], errors="coerce")
    return medals.loc[medal_years.isna() | ~medal_years.isin(set(held_years))]


@register_check("team_country_mapping")
def check_team_mapping(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Require a country code or an explicit no-current-country mapping for each cleaned team."""
    if _missing(data, "medals_clean"):
        raise KeyError("medals_clean")
    frame = data["medals_clean"]
    if "team_original" not in frame and "team_clean" not in frame:
        raise KeyError("medals_clean missing team_original/team_clean")
    if "country_code" not in frame and "mapping_type" not in frame:
        raise KeyError("medals_clean missing country_code/mapping_type")
    country_ok = pd.Series(False, index=frame.index)
    if "country_code" in frame:
        country_ok = frame["country_code"].notna() & frame["country_code"].astype(str).str.strip().ne("")
    no_country = (
        frame["mapping_type"].eq("no_current_country")
        if "mapping_type" in frame else pd.Series(False, index=frame.index)
    )
    return frame.loc[~(country_ok | no_country)]


@register_check("games_dates_complete")
def check_games_dates(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Require an opening and a closing date for every held Games in the parsed date table."""
    if _missing(data, "games_dates") or _missing(data, "games_index"):
        raise KeyError("games_dates or games_index")
    dates = data["games_dates"]
    index = data["games_index"]
    if not {"games_year", "opening_date", "closing_date"}.issubset(dates.columns):
        raise KeyError("games_dates missing games_year/opening_date/closing_date")
    held = pd.to_numeric(index.loc[index["status"].eq("held"), "games_year"], errors="coerce").dropna()
    have = pd.to_numeric(dates.loc[
        dates["opening_date"].notna() & dates["closing_date"].notna(), "games_year"
    ], errors="coerce").dropna()
    missing = dates.loc[
        pd.to_numeric(dates["games_year"], errors="coerce").isin(set(held))
        & (dates["opening_date"].isna() | dates["closing_date"].isna())
    ]
    absent = held.loc[~held.isin(set(have))]
    if len(absent):
        extra = pd.DataFrame({"games_year": absent, "opening_date": pd.NA, "closing_date": pd.NA})
        return pd.concat([missing, extra], ignore_index=True)
    return missing


@register_check("bahrain_2024_ranking")
def check_bahrain_ranking(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Require Bahrain, mapped from the BRN team label, to appear in the 2024 per-million ranking."""
    if _missing(data, "efficiency_ranking"):
        raise KeyError("efficiency_ranking")
    if VALIDATION_SAMPLE_N is not None:
        LOGGER.info("Sample run: the Bahrain ranking check applies to the full dataset only")
        return pd.DataFrame()
    ranking = data["efficiency_ranking"]
    if not {"country_code", "games_year"}.issubset(ranking.columns):
        raise KeyError("efficiency_ranking missing country_code/games_year")
    year = pd.to_numeric(ranking["games_year"], errors="coerce")
    rows = ranking.loc[year.eq(2024) & ranking["country_code"].astype("string").eq("BHR")]
    if rows.empty:
        return pd.DataFrame([{
            "country_code": "BHR", "games_year": 2024,
            "problem": "Bahrain is missing from the 2024 medals-per-million ranking",
        }])
    return rows.iloc[0:0]


@register_check("population_positive")
def check_population(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Require every present population value to be numeric and greater than zero."""
    if _missing(data, "indicators_long"):
        raise KeyError("indicators_long")
    frame = data["indicators_long"]
    if "population" not in frame:
        raise KeyError("population")
    present = frame["population"].notna()
    numeric = pd.to_numeric(frame["population"], errors="coerce")
    return frame.loc[present & (numeric.isna() | numeric.le(0))]


@register_check("gdp_positive")
def check_gdp(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Require every present GDP value to be numeric and greater than zero."""
    if _missing(data, "indicators_long"):
        raise KeyError("indicators_long")
    frame = data["indicators_long"]
    if "gdp_usd" not in frame:
        raise KeyError("gdp_usd")
    present = frame["gdp_usd"].notna()
    numeric = pd.to_numeric(frame["gdp_usd"], errors="coerce")
    return frame.loc[present & (numeric.isna() | numeric.le(0))]


@register_check("indicator_country_year_unique")
def check_indicator_unique(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Ensure every country/year pair is unique before integration uses a many-to-one merge."""
    if _missing(data, "indicators_long"):
        raise KeyError("indicators_long")
    frame = data["indicators_long"]
    if not {"country_code", "year"}.issubset(frame.columns):
        raise KeyError("indicators country_code/year")
    return frame.loc[frame.duplicated(["country_code", "year"], keep=False)]


@register_check("no_regional_aggregates")
def check_no_aggregates(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Derive aggregate codes from World Bank metadata instead of maintaining a stale list."""
    if _missing(data, "final"):
        raise KeyError("medals_by_games_team")
    if "country_code" not in data["final"]:
        raise KeyError("final missing country_code")
    if _missing(data, "wb_country_metadata"):
        raise KeyError("wb_country_metadata")
    metadata = data["wb_country_metadata"]
    if not {"Country Code", "Region"}.issubset(metadata.columns):
        raise KeyError("wb_country_metadata missing Country Code/Region")
    empty_region = metadata["Region"].fillna("").astype(str).str.strip().eq("")
    aggregate_codes = set(metadata.loc[empty_region, "Country Code"].dropna().astype(str))
    aggregate_codes.update(
        str(code) for code in get("cleaning", "reviewed_aggregate_codes")
    )
    return data["final"].loc[data["final"]["country_code"].astype(str).isin(aggregate_codes)]


@register_check("raw_final_rejected_balance")
def check_row_balance(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Use the reconciler's explicit difference column to locate source balance failures."""
    reports = PROJECT_ROOT / str(get("paths", "reports"))
    if VALIDATION_SAMPLE_N is not None:
        reports = reports / "sample"
    row_counts_path = reports / "row_counts.csv"
    if not row_counts_path.exists():
        raise KeyError("row_counts.csv")
    counts = pd.read_csv(row_counts_path)
    if not {"source", "raw", "final", "rejected"}.issubset(counts.columns):
        raise KeyError("row_counts.csv contract")
    difference = pd.to_numeric(counts["raw"], errors="coerce").fillna(0) - (
        pd.to_numeric(counts["final"], errors="coerce").fillna(0)
        + pd.to_numeric(counts["rejected"], errors="coerce").fillna(0)
    )
    return counts.loc[difference.ne(0)]


def run_all(
    data_dict: dict[str, pd.DataFrame],
    sample_n: int | None = None,
) -> list[CheckResult]:
    """Run the registry, write every failure table and publish the resulting status report."""
    global VALIDATION_SAMPLE_N
    VALIDATION_SAMPLE_N = sample_n
    results: list[CheckResult] = []
    for name, function in CHECKS:
        try:
            failures = function(data_dict)
            _write_failures(name, failures)
            if len(failures):
                results.append(CheckResult(name, False, len(failures), "FAILED"))
            else:
                results.append(CheckResult(name, True, 0, "PASSED"))
        except (KeyError, FileNotFoundError) as error:
            _write_failures(name, pd.DataFrame())
            results.append(CheckResult(name, False, 0, f"SKIPPED (input missing: {error.args[0]})"))
    report = [
        "# Validation Report", "",
        "| Name | Passed | Failing rows | Detail |", "|---|---:|---:|---|",
    ]
    for result in results:
        status = "PASSED" if result.passed else (
            "SKIPPED" if result.detail.startswith("SKIPPED") else "FAILED"
        )
        report.append(f"| {result.name} | {status} | {result.failing_rows} | {result.detail} |")
    report_path = PROJECT_ROOT / str(get("paths", "reports"))
    if sample_n is not None:
        report_path = report_path / "sample"
    report_path.mkdir(parents=True, exist_ok=True)
    (report_path / "validation_report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    LOGGER.info(
        "Validation finished: passed=%d failed=%d skipped=%d",
        sum(result.passed for result in results),
        sum(result.detail == "FAILED" for result in results),
        sum(result.detail.startswith("SKIPPED") for result in results),
    )
    return results


def _load_medals_clean(sample_n: int | None = None) -> pd.DataFrame | None:
    """Read the single R4 all-Games cleaned medal table."""
    clean_dir = PROJECT_ROOT / str(get("paths", "interim"))
    if sample_n is not None:
        clean_dir = clean_dir / "sample"
    clean_path = clean_dir / "medals_clean.csv"
    return pd.read_csv(clean_path) if clean_path.exists() else None


def validate_stage(sample_n: int | None = None, **_: object) -> None:
    """Load contract paths, run every check, and raise only for real failed rows."""
    data: dict[str, pd.DataFrame] = {}
    interim_root = PROJECT_ROOT / str(get("paths", "interim"))
    interim = interim_root
    final = PROJECT_ROOT / str(get("paths", "final"))
    if sample_n is not None:
        interim = interim / "sample"
        final = final / "sample"
    candidates = {
        "medals": interim / "medals_stacked.csv",
        "games_index": interim_root / "games_index.csv",
        "indicators_long": interim / "indicators_long.csv",
        "final": final / "medals_by_games_team.csv",
        "wb_country_metadata": interim_root / "wb_country_metadata.csv",
        "efficiency_ranking": final / "efficiency_ranking.csv",
        "games_dates": interim_root / "games_dates.csv",
    }
    for key, path in candidates.items():
        if path.exists():
            data[key] = pd.read_csv(path)
    clean = _load_medals_clean(sample_n)
    if clean is not None:
        data["medals_clean"] = clean
    results = run_all(data, sample_n)
    skipped = [result for result in results if result.detail.startswith("SKIPPED")]
    failures = [result for result in results if result.detail == "FAILED"]
    if skipped:
        names = ", ".join(result.name for result in skipped)
        raise RuntimeError(f"Validation inputs are missing; checks cannot be skipped: {names}")
    if failures:
        names = ", ".join(f"{result.name} ({result.failing_rows})" for result in failures)
        raise RuntimeError(f"Validation failed: {names}")
    final_path = final / "medals_by_games_team.csv"
    if final_path.exists() and sample_n is None:
        from scripts.fill_readme import update_readme

        update_readme()


def main() -> None:
    """Run validation directly when invoked as a module."""
    validate_stage()


if __name__ == "__main__":
    main()
