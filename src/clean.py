"""Cleaning pipeline placeholder for R4."""

from __future__ import annotations
from pathlib import Path
from typing import Any
import pandas as pd
from .cleaning_utils import (
    log_step, missing_share, normalize_text, reject_rows, reset_changelog,
    reset_rejected, set_changelog_path, validate_required_columns,
)
from .config import PROJECT_ROOT, get
from .logging_setup import get_logger
from .text_features import add_text_features, has_footnote_marker, has_host_marker
from .team_mapping import (
    apply_team_mapping, load_parsed_medals, team_mapping_stage, write_fuzzy_review,
)

LOGGER = get_logger("clean")
PARSED_COLUMNS = [
    "games_year", "rank_raw", "team_raw", "team_text_clean", "noc_code",
    "gold", "silver", "bronze", "total_raw", "host_flag", "source_layout",
]
CLEAN_COLUMNS = [
    "games_year", "team_original", "team_clean", "country_code", "mapping_type",
    "rank_raw", "rank_clean", "gold", "silver", "bronze", "total_raw", "host_flag",
]
WB_SOURCES = {
    "wb_population": "wb_population_raw.csv",
    "wb_gdp": "wb_gdp_raw.csv",
}
WB_ID_COLUMNS = ["Country Name", "Country Code", "Indicator Name", "Indicator Code"]
MEDALS_SOURCE = "medals_clean"


class CleaningError(RuntimeError):
    """Raised when the cleaning stage cannot continue safely."""


def _p(*parts: str) -> Path:
    return PROJECT_ROOT.joinpath(*parts)


def load_wb_metadata(path: Path | None = None) -> pd.DataFrame:
    target = Path(path) if path else _p(str(get("paths", "interim")), "wb_country_metadata.csv")
    return pd.read_csv(target, encoding="utf-8-sig")


def aggregate_codes(metadata: pd.DataFrame, wb_codes: list[str], api_codes: set[str]) -> set[str]:
  
    empty_region = set(metadata.loc[metadata["Region"].isna(), "Country Code"])
    reviewed = set(get("cleaning", "reviewed_aggregate_codes"))
    found = (empty_region | reviewed) & set(wb_codes)
    return {code for code in found if code not in api_codes}


def clean_worldbank(raw: pd.DataFrame, source: str, aggregates: set[str],
                    overrides: dict[str, str], rejected_dir: Path | None = None
                    ) -> pd.DataFrame:
  
    validate_required_columns(raw, WB_ID_COLUMNS)
    df = raw.copy()
    year_cols = [c for c in df.columns if c not in WB_ID_COLUMNS]
    df["Country Code"] = df["Country Code"].map(normalize_text).astype("object").str.upper()
    n_raw = len(df)

    if df["Country Code"].isna().any():
        bad = df[df["Country Code"].isna()]
        reject_rows(bad, "missing_country_code", source, rejected_dir)
        df = df.drop(bad.index)
        log_step(source, "Country Code", "MV-5 missing country code rejected", len(bad),
                 bad["Country Name"].iloc[0] if "Country Name" in bad else "<blank code>",
                 "rejected: missing_country_code")

    is_agg = df["Country Code"].isin(aggregates)
    aggregate_example = df.loc[is_agg, "Country Name"].iloc[0] if is_agg.any() else "no aggregates"
    reject_rows(df[is_agg], "aggregate", source, rejected_dir)
    df = df[~is_agg].copy()
    log_step(source, "Country Code", "MV-5 regional aggregates removed (reason: aggregate)",
             int(is_agg.sum()), aggregate_example, "rejected: aggregate")

    if df["Country Code"].duplicated().any():
        raise CleaningError(f"{source}: duplicated country codes after cleaning")

    renamed = df["Country Code"].isin(overrides)
    if renamed.any():
        df["Country Code"] = df["Country Code"].replace(overrides)
        first_renamed = df.loc[renamed, "Country Code"].iloc[0]
        source_code = next((old for old, new in overrides.items()
                            if new == first_renamed), "WB code")
        log_step(source, "Country Code", "standardise to ISO alpha-3 used by REST Countries "
                 + ";".join(f"{k}->{v}" for k, v in overrides.items()),
                 int(renamed.sum()), source_code, first_renamed)

    for col in year_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    values = df[year_cols]
    non_positive = values.le(0)
    if non_positive.any().any():
        count = int(non_positive.sum().sum())
        first_cell = values.where(non_positive).stack().iloc[0]
        df[year_cols] = values.mask(non_positive)
        log_step(source, "year columns", "MV-4 non-positive value set to NaN", count,
                 first_cell, "NaN")
    else:
        log_step(source, "year columns", "MV-4 non-positive value set to NaN", 0,
                 "no non-positive value", "no non-positive value")

    nan_cells = int(df[year_cols].isna().sum().sum())
    log_step(source, "year columns", "MV-3 missing values kept as NaN (no filling)",
             nan_cells, "empty cell", "NaN (kept, not filled)")
    return df.reset_index(drop=True)



def _to_count(series: pd.Series) -> tuple[pd.Series, pd.Series, pd.Series]:
    text = series.map(normalize_text).astype("object")
    numeric = pd.to_numeric(text, errors="coerce")
    not_numeric = numeric.isna()
    invalid_number = (~not_numeric) & ((numeric < 0) | (numeric % 1 != 0))
    return numeric, not_numeric, invalid_number


def _log_text_rules(df: pd.DataFrame, step: str) -> None:
    """Record the three text rules with a real before/after pair taken from the parsed rows."""
    if "team_raw" not in df.columns:
        return
    raw = df["team_raw"].astype("string")
    stripped = df["team_original"].astype("string")
    normalised = df["team_clean"].astype("string")
    differs = raw.notna() & stripped.notna() & raw.ne(stripped)
    footnote = differs & raw.map(lambda value: has_footnote_marker(str(value))
                                 if pd.notna(value) else False)
    host = differs & ~footnote & raw.map(lambda value: has_host_marker(str(value))
                                        if pd.notna(value) else False)
    other = differs & ~footnote & ~host
    for mask, rule in [
        (footnote, "Text-1 footnote markers removed from the team label"),
        (host, "Text-2 host marker removed from the team label"),
        (other, "Text-3 parenthetical note or dagger marker removed from the team label"),
    ]:
        count = int(mask.sum())
        log_step(step, "team_text_clean", rule, count,
                 raw[mask].iloc[0] if count else "no matching row",
                 stripped[mask].iloc[0] if count else "no matching row")
    renormalised = stripped.notna() & normalised.notna() & stripped.ne(normalised)
    count = int(renormalised.sum())
    if count:
        before_value = stripped[renormalised].iloc[0]
        after_value = normalised[renormalised].iloc[0]
    else:
        # No label needed normalising this run. Show a real non-ASCII label unchanged so the
        # rule is evidenced by data instead of an invented example.
        candidates = stripped[stripped.notna() & stripped.map(
            lambda value: any(ord(char) > 127 for char in str(value)))]
        if not len(candidates):
            candidates = stripped[stripped.notna()]
        before_value = candidates.iloc[0] if len(candidates) else "no matching row"
        after_value = before_value
    log_step(step, "team_clean", "Text-4 name normalisation (unicode NFC, NBSP, whitespace)", count,
             before_value, after_value)


def clean_medals(parsed: pd.DataFrame, mapping: pd.DataFrame, games_label: str = "all",
                 rejected_dir: Path | None = None) -> pd.DataFrame:
    validate_required_columns(parsed, PARSED_COLUMNS)
    df = parsed.copy().astype("object")
    n_raw = len(df)
    rejected_total = 0
    step = f"medals {games_label}"
    medal_cols = list(get("cleaning", "medal_columns"))

   
    # team_original keeps the scraped label with host markers and footnotes already removed
    # (the scraper writes them to team_text_clean); team_clean is the normalised match key.
    df["team_original"] = df["team_text_clean"].astype("string").str.strip()
    df["team_clean"] = df["team_text_clean"].map(normalize_text).astype("object")
    _log_text_rules(df, step)
    df["noc_code"] = df["noc_code"].map(normalize_text).astype("object").str.upper()
    df["games_year"] = pd.to_numeric(df["games_year"], errors="coerce")

    def _drop(mask: pd.Series, reason: str, rule: str, column: str) -> None:
        nonlocal df, rejected_total
        example_column = column.split("+")[0]
        if mask.any():
            sample = df.loc[mask, example_column] if example_column in df.columns else None
            before_value = sample.iloc[0] if sample is not None and len(sample) else "<none>"
            rejected_total += reject_rows(
                df[mask].drop(columns=["team_original", "team_clean"]), reason,
                MEDALS_SOURCE, rejected_dir)
            df = df[~mask]
            after_value = f"rejected: {reason}"
        else:
            before_value, after_value = "no matching row", "no matching row"
        log_step(step, column, rule, int(mask.sum()), before_value, after_value)

    _drop(df["games_year"].isna(), "invalid_games_year", "reject non-numeric games_year", "games_year")
    _drop(df["team_clean"].isna(), "missing_team_name", "reject empty team name", "team_text_clean")
    _drop(df["noc_code"].isna(), "missing_noc_code", "reject team without NOC code", "noc_code")

    for col in medal_cols:
        numeric, not_numeric, invalid_number = _to_count(df[col])
        df[col] = numeric
        _drop(not_numeric, f"non_numeric_{col}_count", f"MV-1 missing or non-numeric {col} rejected", col)
        _drop(invalid_number, f"negative_or_fractional_{col}_count",
              f"MV-1 negative or fractional {col} rejected", col)
        df[col] = df[col].astype("Int64") if not df.empty else df[col]

    df["games_year"] = df["games_year"].astype(int)

    key = ["games_year", "noc_code", "team_clean"]
    medal_key = key + medal_cols
    exact_dup = df.duplicated(medal_key, keep="first")
    _drop(exact_dup, "exact_duplicate", "drop repeated identical (Games, team) row", "games_year+team")
    conflicting = df.duplicated(key, keep=False)
    _drop(conflicting, "conflicting_duplicate",
          "reject every row of a (Games, team) with different counts", "games_year+team")

    df = _with_rank_clean(df)
    df = apply_team_mapping(df, mapping, noc_col="noc_code", team_col="team_clean")
    teams_without_country = int((df["mapping_type"] == "no_current_country").sum())
    unmapped_example = (df.loc[df["mapping_type"].eq("no_current_country"), "team_original"].iloc[0]
                        if teams_without_country else "no unmapped team")
    log_step(step, "country_code", "MV-6 no_current_country rows kept with empty country_code",
             teams_without_country, unmapped_example, "empty country_code (row kept)")

    df["host_flag"] = df["host_flag"].astype(str).str.strip().str.lower().map(
        {"true": True, "false": False}).astype("boolean")
    # Stable sort on the Games only: inside a Games the rows keep the medal table's order,
    # which is the rank order the source page prints.
    out = df[CLEAN_COLUMNS].sort_values("games_year", kind="stable").reset_index(drop=True)
    if len(out) + rejected_total != n_raw:
        raise CleaningError(
            f"{step}: raw {n_raw} != final {len(out)} + rejected {rejected_total}")
    return out


def clean_rank_values(ranks: pd.Series) -> pd.Series:
    """Return numeric ranks, a tie for a blank cell, and nothing for a dash.

    A numeric cell keeps its value. A blank cell is a published tie, so it takes the last
    numeric rank above it. A non-numeric cell such as an en dash stays missing and does not
    break the chain: the ranks after it are not shifted.
    """
    raw = ranks.astype("string").str.strip()
    numeric = pd.to_numeric(raw, errors="coerce")
    empty = raw.isna() | raw.eq("")
    non_numeric = (~empty) & numeric.isna()

    cleaned = numeric.copy()
    cleaned[non_numeric] = pd.NA
    cleaned = cleaned.ffill()
    cleaned[non_numeric] = pd.NA
    return cleaned.astype("float64")


def _with_rank_clean(df: pd.DataFrame) -> pd.DataFrame:
    """Add rank_clean per Games, in the medal table's own row order."""
    frame = df.copy()
    frame["rank_clean"] = (frame.groupby("games_year", group_keys=False)["rank_raw"]
                           .apply(clean_rank_values))
    raw = frame["rank_raw"].astype("string").str.strip()
    blanks = int((raw.isna() | raw.eq("")).sum())
    LOGGER.info("rank_clean: %d blank ranks tied to the previous rank, %d left missing",
                max(blanks - int(frame["rank_clean"].isna().sum()), 0), int(frame["rank_clean"].isna().sum()))
    return frame


def check_reconciliation(source: str, raw: int, final: int, rejected: int) -> dict[str, Any]:
  
    difference = raw - final - rejected
    if difference != 0:
        raise CleaningError(
            f"Row-count reconciliation failed for {source}: raw {raw} != final {final} "
            f"+ rejected {rejected} (difference {difference})")
    LOGGER.info("reconciled %s: raw=%d final=%d rejected=%d", source, raw, final, rejected)
    return {"source": source, "raw": raw, "final": final, "rejected": rejected, "difference": 0}


def _rejected_count(source: str, rejected_dir: Path | None = None) -> int:
    from .cleaning_utils import rejected_path
    path = rejected_path(source, rejected_dir)
    return len(pd.read_csv(path)) if path.exists() else 0


def clean_stage(offline: bool = True, download: bool = False, sample_n: int | None = None,
                **_: Any) -> dict[str, Any]:
    interim = _p(str(get("paths", "interim")))
    rejected_dir = _p(str(get("paths", "rejected")))
    # A sample run reads the sampled raw tables and writes every output, reject file and
    # changelog row below a ``sample/`` subfolder, so it can never overwrite production.
    sample_mode = sample_n is not None
    out_interim = interim / "sample" if sample_mode else interim
    reports_dir = _p(str(get("paths", "reports")))
    if sample_mode:
        out_interim.mkdir(parents=True, exist_ok=True)
        rejected_dir = rejected_dir / "sample"
        reports_dir = reports_dir / "sample"
        reports_dir.mkdir(parents=True, exist_ok=True)
    set_changelog_path(reports_dir / "cleaning_changelog.csv")
    reset_changelog()
    for source in [*WB_SOURCES, MEDALS_SOURCE]:
        reset_rejected(source, rejected_dir)

    summary: dict[str, Any] = {"reconciliation": []}
    before_after: dict[str, tuple[pd.DataFrame, pd.DataFrame]] = {}

  
    metadata = load_wb_metadata()
    api_codes = set(pd.read_csv(interim / "country_crosswalk.csv", encoding="utf-8-sig")["cca3"])
    overrides = dict(get("cleaning", "wb_code_overrides"))
    for source, raw_name in WB_SOURCES.items():
        raw_path = interim / raw_name
        if sample_mode:
            sampled = raw_path.with_name(f"{raw_path.stem}_sample{raw_path.suffix}")
            if sampled.exists():
                raw_path = sampled
        raw = pd.read_csv(raw_path)
        aggregates = aggregate_codes(metadata, raw["Country Code"].tolist(), api_codes)
        clean = clean_worldbank(raw, source, aggregates, overrides, rejected_dir)
        out_path = out_interim / raw_name.replace("_raw.csv", "_clean_wide.csv")
        clean.to_csv(out_path, index=False, encoding="utf-8")
        summary["reconciliation"].append(check_reconciliation(
            source, len(raw), len(clean), _rejected_count(source, rejected_dir)))
        before_after[source] = (raw, clean)

 
    parsed_dir = interim / "medals_parsed"
    if sample_mode and (parsed_dir / "sample").exists():
        parsed_dir = parsed_dir / "sample"
    # The download stage decides what a sample covers (its first N Games editions), so the
    # cleaning stage cleans exactly the rows it was handed and reconciles against them.
    parsed = load_parsed_medals(parsed_dir)
    mapping = team_mapping_stage(parsed)
    # Fuzzy name matches are review candidates only: this writes the review file and never
    # feeds country_code. A rerun keeps whatever a reviewer already decided.
    write_fuzzy_review(
        pd.read_csv(interim / "team_inventory.csv", dtype="string"),
        output=out_interim / "fuzzy_review.csv",
    )
    out_dir = out_interim / "medals_clean"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("games_*.csv"):
        old.unlink()
    cleaned_all = clean_medals(parsed, mapping, games_label="all Games", rejected_dir=rejected_dir)
    final_rows = 0
    for year, part in cleaned_all.groupby("games_year", sort=True):
        part.to_csv(out_dir / f"games_{year}.csv", index=False, encoding="utf-8")
        final_rows += len(part)
    summary["reconciliation"].append(check_reconciliation(
        MEDALS_SOURCE, len(parsed), final_rows, _rejected_count(MEDALS_SOURCE, rejected_dir)))

  
    # The stacked cleaned table is what figures.py and cleaning_figures.py both read.
    cleaned_all.to_csv(out_interim / "medals_clean.csv", index=False, encoding="utf-8")

    # Role 3 text features are computed from the cleaned label, saved next to the cleaned
    # table, and documented in the data dictionary. ``noc_code`` is renamed because the real
    # NOC code comes from the source, not from the label text.
    features = add_text_features(cleaned_all[["games_year", "team_original", "country_code"]])
    features = features.rename(columns={"noc_code": "noc_code_in_text"})
    features.to_csv(out_interim / "medals_text_features.csv", index=False, encoding="utf-8")
    LOGGER.info("Wrote %d rows of text features with %d feature columns",
                len(features), len(features.columns) - 3)

    from .cleaning_figures import make_cleaning_figures
    summary["figures"] = make_cleaning_figures(sample_n=sample_n)

    pd.DataFrame(summary["reconciliation"]).to_csv(
        reports_dir / "cleaning_reconciliation.csv", index=False, encoding="utf-8")
    LOGGER.info("clean stage finished: %s", summary["reconciliation"])
    return summary

