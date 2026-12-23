"""Cached loading and the aggregation rules every page shares.

Every number shown in the app is read from the files the pipeline writes under
``data/`` and ``reports/``. Nothing here invents a value: a missing population
or GDP stays NaN and the pages render it as "No data", never as zero.

Aggregation rules encoded here (see the project brief):

* Several teams can map to one country in the same Games (East and West
  Germany, for example). Medals are summed per country and Games year, and the
  population/GDP of that country-year is counted once, before any division.
* Population and GDP are never summed across years.
* Teams without a current country stay in medal totals but leave the
  country-level tables, because they have no population or GDP row.
* ``total_calc`` is the medal total column; ``held_year`` is the year the
  Games were actually held (2020 -> 2021).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
import yaml

APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parent
FINAL_DIR = REPO_ROOT / "data" / "final"
INTERIM_DIR = REPO_ROOT / "data" / "interim"
REPORTS_DIR = REPO_ROOT / "reports"
ASSETS_DIR = APP_DIR / "assets"

MEDAL_COLUMNS = ("gold", "silver", "bronze", "total_raw", "total_calc")
MEASURES = {
    "Total medals": "total_calc",
    "Gold": "gold",
    "Silver": "silver",
    "Bronze": "bronze",
}
MEASURE_LABELS = {value: key for key, value in MEASURES.items()}
NO_DATA = "No data"


# --------------------------------------------------------------------------- #
# Configuration and raw files
# --------------------------------------------------------------------------- #
@st.cache_data(show_spinner=False)
def load_config() -> dict:
    """Read config.yaml so thresholds come from the project, not from the app."""
    with open(REPO_ROOT / "config.yaml", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


@st.cache_data(show_spinner=False)
def default_min_population() -> int:
    """Ranking population floor, taken from config.yaml."""
    return int(load_config()["thresholds"]["min_population_for_ranking"])


@st.cache_data(show_spinner=False)
def figure_games_year() -> int:
    """The Games year the pipeline uses for its required figures."""
    return int(load_config()["figure_games_year"])


@st.cache_data(show_spinner=False)
def ranking_top_n() -> int:
    """How many countries the pipeline's per-capita ranking keeps."""
    return int(load_config()["analysis"]["ranking_top_n"])


@st.cache_data(show_spinner=False)
def load_medals() -> pd.DataFrame:
    """Team-level medal table (one row per team and Games), typed for charts."""
    frame = pd.read_csv(FINAL_DIR / "medals_by_games_team.csv")
    frame["country_code"] = frame["country_code"].astype("string")
    for column in ("games_year", "held_year", *MEDAL_COLUMNS):
        frame[column] = pd.to_numeric(frame[column], errors="coerce").astype("Int64")
    for column in ("population", "gdp_usd", "rank_clean"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["host_flag"] = frame["host_flag"].fillna(False).astype(bool)
    frame["has_country"] = frame["country_code"].notna()
    frame["region"] = frame["region"].fillna("")
    frame["subregion"] = frame["subregion"].fillna("")
    frame["name_common"] = frame["name_common"].fillna("")
    frame["team_label"] = frame["team_original"].astype(str)
    return frame


@st.cache_data(show_spinner=False)
def load_ranking() -> pd.DataFrame:
    """Country-level efficiency ranking written by the analysis stage."""
    frame = pd.read_csv(FINAL_DIR / "efficiency_ranking.csv")
    for column in ("games_year", "total_calc", "rank"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    for column in ("medals_per_million", "medals_per_billion_gdp"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


@st.cache_data(show_spinner=False)
def load_egypt() -> pd.DataFrame:
    """Egypt case-study table from the pipeline."""
    frame = pd.read_csv(FINAL_DIR / "egypt_case_study.csv")
    for column in ("games_year", "gold", "silver", "bronze", "total_calc"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce").astype("Int64")
    for column in ("population", "gdp_usd"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


@st.cache_data(show_spinner=False)
def load_dictionary() -> pd.DataFrame:
    """Data dictionary published with the final tables."""
    return pd.read_csv(FINAL_DIR / "data_dictionary.csv")


@st.cache_data(show_spinner=False)
def load_row_counts() -> pd.DataFrame:
    """Raw / final / rejected counts per source."""
    return pd.read_csv(REPORTS_DIR / "row_counts.csv")


@st.cache_data(show_spinner=False)
def load_changelog() -> pd.DataFrame:
    """Cleaning changelog written by the cleaning stage."""
    return pd.read_csv(REPORTS_DIR / "cleaning_changelog.csv")


@st.cache_data(show_spinner=False)
def load_merge_log() -> pd.DataFrame:
    """Merge evidence (matched and one-side-only rows) from the integrate stage."""
    entries = json.loads((INTERIM_DIR / "merge_log.json").read_text(encoding="utf-8"))
    return pd.DataFrame(entries)


@st.cache_data(show_spinner=False)
def load_validation() -> pd.DataFrame:
    """Validation checks, parsed from the markdown report the pipeline writes."""
    text = (REPORTS_DIR / "validation_report.md").read_text(encoding="utf-8")
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|") or set(line) <= {"|", "-", ":", " "}:
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != 4 or cells[0].lower() == "name":
            continue
        rows.append(
            {
                "check": cells[0],
                "status": cells[1],
                "failing_rows": pd.to_numeric(cells[2], errors="coerce"),
                "detail": cells[3],
            }
        )
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def load_parsed_medals() -> pd.DataFrame:
    """Medal rows as parsed from the source, before cleaning (Figure 1 input)."""
    files = sorted((INTERIM_DIR / "medals_parsed").glob("games_*.csv"))
    if not files:
        return pd.DataFrame()
    return pd.concat([pd.read_csv(path) for path in files], ignore_index=True)


@st.cache_data(show_spinner=False)
def load_medals_clean() -> pd.DataFrame:
    """Medal rows after cleaning (Figure 1 comparison input)."""
    return pd.read_csv(INTERIM_DIR / "medals_clean.csv")


@st.cache_data(show_spinner=False)
def load_population_pair() -> tuple[pd.DataFrame, pd.DataFrame]:
    """World Bank population before and after aggregate removal (Figure 2 input)."""
    raw = pd.read_csv(INTERIM_DIR / "wb_population_raw.csv")
    clean = pd.read_csv(INTERIM_DIR / "wb_population_clean_wide.csv")
    return raw, clean


# --------------------------------------------------------------------------- #
# Aggregation
# --------------------------------------------------------------------------- #
def country_games(medals: pd.DataFrame) -> pd.DataFrame:
    """Collapse team rows to one row per country and Games year.

    Medals are summed, so East and West Germany become one German row in 1968,
    1972, 1976 and 1988. Population and GDP are taken once for that
    country-year, never summed across the teams or across years.
    """
    known = medals.loc[medals["has_country"]].copy()
    if known.empty:
        return pd.DataFrame(
            columns=[
                "games_year", "country_code", "name_common", "gold", "silver",
                "bronze", "total_calc", "population", "gdp_usd", "region",
                "subregion", "host_flag", "held_year", "teams",
            ]
        )
    grouped = known.groupby(["games_year", "country_code"], as_index=False, dropna=False).agg(
        name_common=("name_common", "first"),
        gold=("gold", "sum"),
        silver=("silver", "sum"),
        bronze=("bronze", "sum"),
        total_calc=("total_calc", "sum"),
        population=("population", "first"),
        gdp_usd=("gdp_usd", "first"),
        region=("region", "first"),
        subregion=("subregion", "first"),
        host_flag=("host_flag", "any"),
        held_year=("held_year", "first"),
        teams=("team_label", lambda values: ", ".join(sorted(set(values)))),
    )
    for column in ("gold", "silver", "bronze", "total_calc"):
        grouped[column] = grouped[column].astype("Int64")
    return grouped


def add_rates(frame: pd.DataFrame, measure: str) -> pd.DataFrame:
    """Add per-million and per-GDP rates; a missing denominator stays NaN."""
    result = frame.copy()
    values = pd.to_numeric(result[measure], errors="coerce")
    population = pd.to_numeric(result["population"], errors="coerce")
    gdp = pd.to_numeric(result["gdp_usd"], errors="coerce")
    population_ok = population.notna() & (population > 0)
    gdp_ok = gdp.notna() & (gdp > 0)
    scale = float(load_config()["analysis"]["population_per_million"])
    gdp_scale = float(load_config()["analysis"]["gdp_per_billion"])
    result["per_million"] = np.nan
    result.loc[population_ok, "per_million"] = values[population_ok] / (population[population_ok] / scale)
    result["per_billion_gdp"] = np.nan
    result.loc[gdp_ok, "per_billion_gdp"] = values[gdp_ok] / (gdp[gdp_ok] / gdp_scale)
    return result


def games_totals(medals: pd.DataFrame) -> pd.DataFrame:
    """Medals per Games over the rows in view, including teams with no country."""
    if medals.empty:
        return pd.DataFrame(columns=["games_year", "gold", "silver", "bronze", "total_calc", "held_year"])
    grouped = medals.groupby("games_year", as_index=False).agg(
        gold=("gold", "sum"),
        silver=("silver", "sum"),
        bronze=("bronze", "sum"),
        total_calc=("total_calc", "sum"),
        held_year=("held_year", "first"),
    )
    for column in ("gold", "silver", "bronze", "total_calc"):
        grouped[column] = grouped[column].astype("Int64")
    return grouped.sort_values("games_year").reset_index(drop=True)


def top_by_rate(
    frame: pd.DataFrame,
    measure: str,
    min_population: int,
    top_n: int | None = None,
) -> tuple[pd.DataFrame, int, int]:
    """Rank countries by medals per million for one Games year.

    Returns the top rows, how many countries were left out for a missing
    population, and how many for falling under the population floor.
    """
    rated = add_rates(frame, measure)
    missing_population = int(rated["population"].isna().sum())
    below_floor = int((rated["population"].notna() & (rated["population"] < min_population)).sum())
    eligible = rated.loc[
        rated["population"].notna()
        & (rated["population"] >= min_population)
        & rated["per_million"].notna()
    ]
    eligible = eligible.sort_values(["per_million", "country_code"], ascending=[False, True], kind="stable")
    limit = ranking_top_n() if top_n is None else top_n
    return eligible.head(limit).reset_index(drop=True), missing_population, below_floor


def fit_wealth_model(frame: pd.DataFrame, measure: str) -> dict:
    """Log-linear fit of medals on population and GDP for one Games year.

    Descriptive only: it says which countries won more or fewer medals than
    their size and economy predict, not why.
    """
    data = frame.copy()
    data[measure] = pd.to_numeric(data[measure], errors="coerce")
    data = data.dropna(subset=[measure, "population", "gdp_usd"])
    data = data.loc[(data[measure] > 0) & (data["population"] > 0) & (data["gdp_usd"] > 0)]
    if len(data) < 4:
        return {"n": len(data), "r2": None, "beta": None, "frame": pd.DataFrame()}
    y = np.log(data[measure].to_numpy(dtype=float))
    design = np.column_stack(
        [
            np.ones(len(data)),
            np.log(data["population"].to_numpy(dtype=float)),
            np.log(data["gdp_usd"].to_numpy(dtype=float)),
        ]
    )
    beta, *_ = np.linalg.lstsq(design, y, rcond=None)
    predicted = design @ beta
    residual = y - predicted
    ss_res = float(np.sum(residual**2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = None if ss_tot == 0 else 1 - ss_res / ss_tot
    scored = data.assign(predicted_log=predicted, residual_log=residual)
    return {"n": int(len(data)), "r2": r2, "beta": beta, "frame": scored}


def host_effect(medals: pd.DataFrame, measure: str) -> pd.DataFrame:
    """Each host's medal share in its own Games, the Games before and after."""
    countries = country_games(medals)
    if countries.empty:
        return pd.DataFrame()
    totals = countries.groupby("games_year")[measure].sum().rename("games_total")
    table = countries.merge(totals, left_on="games_year", right_index=True, how="left")
    table["share"] = table[measure] / table["games_total"].replace(0, np.nan)
    hosts = table.loc[table["host_flag"]].copy()
    if hosts.empty:
        return pd.DataFrame()
    by_key = table.set_index(["country_code", "games_year"])["share"]
    years = sorted(table["games_year"].unique())
    previous = {year: years[index - 1] if index > 0 else None for index, year in enumerate(years)}
    following = {
        year: years[index + 1] if index + 1 < len(years) else None for index, year in enumerate(years)
    }

    def lookup(code: str, year: int | None) -> float:
        if year is None:
            return np.nan
        return float(by_key.get((code, year), np.nan))

    rows = []
    for row in hosts.itertuples():
        rows.append(
            {
                "games_year": int(row.games_year),
                "country_code": row.country_code,
                "name_common": row.name_common,
                "medals": int(getattr(row, measure)),
                "share": float(row.share),
                "share_before": lookup(row.country_code, previous[int(row.games_year)]),
                "share_after": lookup(row.country_code, following[int(row.games_year)]),
            }
        )
    return pd.DataFrame(rows).sort_values("games_year").reset_index(drop=True)


# --------------------------------------------------------------------------- #
# Data-quality inputs
# --------------------------------------------------------------------------- #
MISSINGNESS_COLUMNS = ["games_year", "rank_raw", "gold", "silver", "bronze", "total_raw", "host_flag"]


@st.cache_data(show_spinner=False)
def missingness_before_after() -> pd.DataFrame:
    """Share of missing values per medal column, before and after cleaning."""
    parsed = load_parsed_medals()
    clean = load_medals_clean()
    if parsed.empty or clean.empty:
        return pd.DataFrame(columns=["column", "before", "after"])
    columns = [
        column for column in MISSINGNESS_COLUMNS if column in parsed.columns and column in clean.columns
    ]
    return pd.DataFrame(
        {
            "column": columns,
            "before": [float(parsed[column].isna().mean() * 100) for column in columns],
            "after": [float(clean[column].isna().mean() * 100) for column in columns],
        }
    ).sort_values("before", ascending=False, kind="stable")


@st.cache_data(show_spinner=False)
def population_before_after() -> tuple[pd.DataFrame, int]:
    """Population values for the configured Games year, before and after cleaning."""
    raw, clean = load_population_pair()
    year = str(figure_games_year())
    if year not in raw.columns or year not in clean.columns:
        return pd.DataFrame(), figure_games_year()
    values = pd.DataFrame(
        {
            "Before aggregate removal": pd.to_numeric(raw[year], errors="coerce"),
            "After aggregate removal": pd.to_numeric(clean[year], errors="coerce"),
        }
    )
    return values.dropna(how="all"), figure_games_year()


def merge_side_counts(merge_log: pd.DataFrame) -> pd.DataFrame:
    """Reshape the merge log into matched / one-side-only counts per merge."""
    if merge_log.empty:
        return pd.DataFrame(columns=["merge", "outcome", "rows"])
    records = []
    for row in merge_log.itertuples():
        records.extend(
            [
                {"merge": row.name, "outcome": "Matched", "rows": int(row.matched_rows)},
                {"merge": row.name, "outcome": "Left only", "rows": int(row.left_only_rows)},
                {"merge": row.name, "outcome": "Right only", "rows": int(row.right_only_rows)},
            ]
        )
    return pd.DataFrame(records)


# --------------------------------------------------------------------------- #
# Formatting helpers
# --------------------------------------------------------------------------- #
def games_label(year: int, held_year: int | None = None) -> str:
    """Label a Games year, flagging the 2020 edition held in 2021."""
    if held_year is not None and int(held_year) != int(year):
        return f"{int(year)} (held {int(held_year)})"
    return str(int(year))


def format_count(value: float | int | None) -> str:
    """Thousands-separated integer, or "No data" when the value is missing."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return NO_DATA
    return f"{int(round(float(value))):,}"


def format_rate(value: float | None) -> str:
    """Two-decimal rate, or "No data"."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return NO_DATA
    return f"{float(value):,.2f}"


def format_money(value: float | None) -> str:
    """Compact US dollar amount with a unit, or "No data"."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return NO_DATA
    value = float(value)
    for scale, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(value) >= scale:
            return f"${value / scale:,.1f}{suffix}"
    return f"${value:,.0f}"


def slug(text: str) -> str:
    """Stable identifier for widget keys built from names."""
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
