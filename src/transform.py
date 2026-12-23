"""Reshape World Bank tables, align Olympic years and stack cleaned medal rows."""

from pathlib import Path
from typing import Any

import pandas as pd

from .config import PROJECT_ROOT, get
from .games_dates import parse_games_dates, write_games_dates
from .integrate import MissingDependencyError
from .logging_setup import get_logger


LOGGER = get_logger("transform")
INVALID_DATE_COLUMNS = [
    "source", "row_number", "games_year", "held_year", "country_code", "value", "reject_reason"
]
INDICATOR_COLUMNS = ["country_code", "year", "population", "gdp_usd"]


def _data_path(section: str, name: str) -> Path:
    """Resolve an input or output from configured roots so stages remain portable."""
    return PROJECT_ROOT / str(get("paths", section)) / name


def _record_invalid(
    invalid_rows: list[dict[str, Any]],
    source: str,
    row_number: int,
    games_year: Any = pd.NA,
    held_year: Any = pd.NA,
    country_code: Any = pd.NA,
    value: Any = pd.NA,
    reason: str = "year could not be converted to an integer",
) -> None:
    """Keep failed conversions explicit so later row counts can account for them."""
    invalid_rows.append({
        "source": source,
        "row_number": row_number,
        "games_year": games_year,
        "held_year": held_year,
        "country_code": country_code,
        "value": value,
        "reject_reason": reason,
    })


def wide_to_long(
    frame: pd.DataFrame,
    value_column: str,
    source_name: str = "worldbank",
    invalid_rows: list[dict[str, Any]] | None = None,
) -> pd.DataFrame:
    """Melt one World Bank indicator while rejecting malformed year labels rather than guessing."""
    required = {"Country Code"}
    if not required.issubset(frame.columns):
        raise KeyError("World Bank table is missing Country Code")
    invalid_rows = invalid_rows if invalid_rows is not None else []
    id_columns = [column for column in ["Country Name", "Country Code", "Indicator Name", "Indicator Code"]
                  if column in frame.columns]
    year_columns = [column for column in frame.columns if column not in id_columns]
    LOGGER.info("%s shape before melt=%s", source_name, frame.shape)
    melted = frame.melt(
        id_vars=id_columns,
        value_vars=year_columns,
        var_name="year",
        value_name=value_column,
    )
    LOGGER.info("%s shape after melt before year conversion=%s", source_name, melted.shape)
    converted_year = pd.to_numeric(melted["year"], errors="coerce")
    invalid = converted_year.isna() | converted_year.mod(1).ne(0)
    for row_number, row in melted.loc[invalid].iterrows():
        code = row["Country Code"]
        _record_invalid(
            invalid_rows, source_name, int(row_number), country_code=code,
            value=row["year"], reason="World Bank year label is invalid",
        )
    melted = melted.loc[~invalid].copy()
    melted["year"] = converted_year.loc[~invalid].astype("int64")
    result = melted.rename(columns={"Country Code": "country_code"})
    result = result[["country_code", "year", value_column]]
    LOGGER.info("%s shape after year conversion=%s", source_name, result.shape)
    return result


def combine_indicators(
    population: pd.DataFrame,
    gdp: pd.DataFrame,
) -> pd.DataFrame:
    """Outer-join the indicators so a missing value in either source remains NaN."""
    LOGGER.info("Indicator shapes before merge: population=%s gdp=%s", population.shape, gdp.shape)
    indicators = population.merge(
        gdp, how="outer", on=["country_code", "year"], validate="one_to_one"
    )
    indicators["year"] = pd.to_numeric(indicators["year"], errors="coerce").astype("int64")
    LOGGER.info("Indicator shape after outer merge=%s", indicators.shape)
    return indicators[INDICATOR_COLUMNS].sort_values(
        ["country_code", "year"], kind="stable"
    ).reset_index(drop=True)


def assign_years(
    medals: pd.DataFrame,
    games_index: pd.DataFrame,
    indicators: pd.DataFrame,
    invalid_rows: list[dict[str, Any]] | None = None,
) -> pd.DataFrame:
    """Use held_year for indicator availability because the displayed Games year can differ."""
    invalid_rows = invalid_rows if invalid_rows is not None else []
    required_medal_columns = {"games_year", "country_code"}
    if not required_medal_columns.issubset(medals.columns):
        raise KeyError("Medals need games_year and country_code")
    if not {"games_year", "held_year", "status"}.issubset(games_index.columns):
        raise KeyError("games_index needs games_year, held_year and status")
    if not {"country_code", "year", "population", "gdp_usd"}.issubset(indicators.columns):
        raise KeyError("indicators_long is missing its contract columns")

    frame = medals.copy().reset_index(drop=True)
    games = games_index.loc[games_index["status"].eq("held")].copy()
    games["games_year"] = pd.to_numeric(games["games_year"], errors="coerce")
    games["held_year"] = pd.to_numeric(games["held_year"], errors="coerce")
    lookup = games.dropna(subset=["games_year"]).drop_duplicates("games_year").set_index(
        "games_year"
    )["held_year"]
    frame["games_year"] = pd.to_numeric(frame["games_year"], errors="coerce")
    frame["held_year"] = frame["games_year"].map(lookup)
    invalid_game_year = frame["games_year"].isna()
    invalid_held_year = frame["held_year"].isna()
    for row_number in frame.index[invalid_game_year | invalid_held_year]:
        row = frame.loc[row_number]
        reason = "invalid games_year" if invalid_game_year.loc[row_number] else "no held Games year in games_index"
        _record_invalid(
            invalid_rows, "medals_clean", int(row_number),
            games_year=row["games_year"], held_year=row["held_year"],
            country_code=row["country_code"], value=row["games_year"], reason=reason,
        )
    frame = frame.loc[~(invalid_game_year | invalid_held_year)].copy()
    frame["games_year"] = frame["games_year"].astype("int64")
    frame["held_year"] = frame["held_year"].astype("int64")

    indicator_years = pd.to_numeric(indicators["year"], errors="coerce")
    invalid_indicator_year = indicator_years.isna() | indicator_years.mod(1).ne(0)
    for row_number, row in indicators.loc[invalid_indicator_year].iterrows():
        _record_invalid(
            invalid_rows, "indicators_long", int(row_number), country_code=row["country_code"],
            value=row["year"], reason="indicator year is invalid",
        )
    usable_indicators = indicators.loc[~invalid_indicator_year].copy()
    usable_indicators["year"] = indicator_years.loc[~invalid_indicator_year].astype("int64")
    usable_indicators = usable_indicators.loc[
        (usable_indicators["year"] >= int(get("indicators", "first_year")))
        & (usable_indicators["population"].notna() | usable_indicators["gdp_usd"].notna())
    ]
    available = set(zip(usable_indicators["country_code"], usable_indicators["year"]))
    frame["indicator_available"] = [
        False if pd.isna(code) or year < int(get("indicators", "first_year"))
        else (code, year) in available
        for code, year in zip(frame["country_code"], frame["held_year"])
    ]
    LOGGER.info(
        "Year alignment kept=%d rejected=%d available=%d",
        len(frame), int(invalid_game_year.sum() + invalid_held_year.sum()),
        int(frame["indicator_available"].sum()),
    )
    return frame


def stack_medals(
    clean_files: list[Path],
    games_index: pd.DataFrame,
    indicators: pd.DataFrame,
    invalid_rows: list[dict[str, Any]] | None = None,
) -> tuple[pd.DataFrame, int]:
    """Stack every per-Games file and calculate totals without replacing the scraped total."""
    invalid_rows = invalid_rows if invalid_rows is not None else []
    frames = []
    raw_rows = 0
    for path in clean_files:
        frame = pd.read_csv(path)
        raw_rows += len(frame)
        LOGGER.info("Read %s shape=%s", path.name, frame.shape)
        frames.append(frame)
    if not frames:
        raise MissingDependencyError("No per-Games cleaned medal files are available to stack")
    medals = pd.concat(frames, ignore_index=True, sort=False)
    LOGGER.info("Stacked medal shape before year alignment=%s", medals.shape)
    aligned = assign_years(medals, games_index, indicators, invalid_rows)
    for column in ["gold", "silver", "bronze"]:
        values = pd.to_numeric(aligned[column], errors="coerce")
        if values.isna().any():
            raise ValueError(f"Cleaned medals contain non-numeric {column} values")
        aligned[column] = values.astype("int64")
    aligned["total_calc"] = aligned["gold"] + aligned["silver"] + aligned["bronze"]
    medal_columns = list(medals.columns)
    output_columns = medal_columns + ["held_year", "total_calc", "indicator_available"]
    aligned = aligned[output_columns]
    LOGGER.info("Stacked medal shape after totals=%s", aligned.shape)
    return aligned, raw_rows


def _write_invalid_dates(rows: list[dict[str, Any]]) -> Path:
    """Always create the rejection file so a clean run has a stable downstream input."""
    path = _data_path("rejected", "invalid_dates.csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=INVALID_DATE_COLUMNS).to_csv(path, index=False, encoding="utf-8")
    return path


def build_indicators_long(
    invalid_rows: list[dict[str, Any]] | None = None,
    sample_n: int | None = None,
) -> pd.DataFrame:
    """Melt, join and persist the population/GDP country-year table without imputing values."""
    invalid_rows = invalid_rows if invalid_rows is not None else []
    interim = _data_path("interim", "")
    if sample_n is not None:
        interim = interim / "sample"
    population_path = interim / "wb_population_clean_wide.csv"
    gdp_path = interim / "wb_gdp_clean_wide.csv"
    missing = [path for path in [population_path, gdp_path] if not path.exists()]
    if missing:
        raise MissingDependencyError("Indicator inputs are missing: " + ", ".join(map(str, missing)))
    population = wide_to_long(
        pd.read_csv(population_path), "population", "wb_population", invalid_rows
    )
    gdp = wide_to_long(pd.read_csv(gdp_path), "gdp_usd", "wb_gdp", invalid_rows)
    indicators = combine_indicators(population, gdp)
    output = interim / "indicators_long.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    indicators.to_csv(output, index=False, encoding="utf-8")
    return indicators


def build_medals_stacked(
    indicators: pd.DataFrame,
    invalid_rows: list[dict[str, Any]] | None = None,
    sample_n: int | None = None,
) -> tuple[pd.DataFrame, int]:
    """Align the single cleaned medal CSV to held years and persist the stacked table."""
    invalid_rows = invalid_rows if invalid_rows is not None else []
    interim = _data_path("interim", "")
    if sample_n is not None:
        interim = interim / "sample"
    clean_path = interim / "medals_clean.csv"
    games_path = _data_path("interim", "games_index.csv")
    if not clean_path.exists() or not games_path.exists():
        raise MissingDependencyError(
            f"Medal stacking requires {clean_path} and {games_path}"
        )
    games_index = pd.read_csv(games_path)
    stacked, raw_rows = stack_medals(
        [clean_path], games_index, indicators, invalid_rows
    )
    stacked.to_csv(interim / "medals_stacked.csv", index=False, encoding="utf-8")
    return stacked, raw_rows


def _write_stacked_count(
    raw: int,
    final: int,
    invalid_rows: list[dict[str, Any]],
    sample_n: int | None = None,
) -> None:
    """Persist the stacking balance so validation sees the same rejected-date count."""
    path = _data_path("reports", "row_counts.csv")
    if sample_n is not None:
        path = _data_path("reports", "sample") / "row_counts.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        counts = pd.read_csv(path)
    else:
        counts = pd.DataFrame(columns=["source", "raw", "final", "rejected", "difference"])
    if not {"source", "raw", "final", "rejected", "difference"}.issubset(counts.columns):
        counts = pd.DataFrame(columns=["source", "raw", "final", "rejected", "difference"])
    rejected = sum(row["source"] == "medals_clean" for row in invalid_rows)
    entry = {
        "source": "medals_stacked",
        "raw": raw,
        "final": final,
        "rejected": rejected,
        "difference": raw - final - rejected,
    }
    counts = counts.loc[counts["source"] != "medals_stacked"]
    counts = pd.concat([counts, pd.DataFrame([entry])], ignore_index=True)
    counts.to_csv(path, index=False, encoding="utf-8")


def transform_stage(sample_n: int | None = None, **_: Any) -> None:
    """Generate long indicators and the single stacked medal table from saved cleaned inputs."""
    games_path = _data_path("interim", "games_index.csv")
    if not games_path.exists():
        raise MissingDependencyError(f"Games index is missing: {games_path}")

    invalid_rows: list[dict[str, Any]] = []
    games_index = pd.read_csv(games_path)
    dates, date_invalid = parse_games_dates(games_index)
    interim = _data_path("interim", "")
    if sample_n is not None:
        interim = interim / "sample"
    write_games_dates(dates, interim / "games_dates.csv")
    invalid_rows.extend(date_invalid)
    LOGGER.info("Games dates: %d of %d editions parsed, %d written to invalid_dates",
                int(dates["opening_date"].notna().sum()), len(dates), len(date_invalid))
    indicators = build_indicators_long(invalid_rows, sample_n)
    stacked, raw_rows = build_medals_stacked(indicators, invalid_rows, sample_n)
    rejected_path = _data_path("rejected", "invalid_dates.csv")
    if sample_n is not None:
        rejected_path = _data_path("rejected", "sample") / "invalid_dates.csv"
    rejected_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(invalid_rows, columns=INVALID_DATE_COLUMNS).to_csv(
        rejected_path, index=False, encoding="utf-8"
    )
    _write_stacked_count(raw_rows, len(stacked), invalid_rows, sample_n)
    if len(stacked) + sum(row["source"] == "medals_clean" for row in invalid_rows) != raw_rows:
        raise ValueError("Stacked medals do not reconcile with the cleaned medal table")
    LOGGER.info(
        "Wrote indicators and stacked medals raw=%d final=%d",
        raw_rows, len(stacked),
    )


def main() -> None:
    """Run transformation directly when invoked as a module."""
    transform_stage()


if __name__ == "__main__":
    main()
