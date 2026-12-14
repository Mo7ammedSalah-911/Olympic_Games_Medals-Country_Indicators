"""Team mapping placeholder for R4."""

from pathlib import Path
import pandas as pd
from .config import PROJECT_ROOT, get
from .cleaning_utils import log_step, reject_rows
from .logging_setup import get_logger

LOGGER = get_logger("team_mapping")


def _path(section: str, default: str) -> Path:
    value = Path(str(get("paths", section, default)))
    return value if value.is_absolute() else PROJECT_ROOT / value


def build_team_inventory() -> pd.DataFrame:
    interim = _path("interim", "data/interim")
    parsed = interim / "medals_parsed"
    files = sorted(parsed.glob("games_*.csv"))
    if not files:
        raise FileNotFoundError(f"No games_*.csv files found in {parsed}")
    frames = []
    required = {"games_year", "noc_code", "team_text_clean"}
    for file in files:
        frame = pd.read_csv(file)
        missing = required - set(frame.columns)
        if missing:
            raise ValueError(f"{file.name} missing columns: {sorted(missing)}")
        frames.append(frame[["games_year", "noc_code", "team_text_clean"]].copy())
    all_teams = pd.concat(frames, ignore_index=True)
    before = len(all_teams)
    all_teams["noc_code"] = all_teams["noc_code"].astype("string").str.strip().str.upper()
    all_teams["team_text_clean"] = all_teams["team_text_clean"].astype("string").str.strip()
    invalid = (all_teams["noc_code"].isna() | all_teams["noc_code"].eq("") |
               all_teams["team_text_clean"].isna() | all_teams["team_text_clean"].eq(""))
    if invalid.any():
        reject_rows(all_teams.loc[invalid], "Missing NOC code or cleaned team name", "team_inventory")
        log_step("Team inventory", "noc_code/team_text_clean", "Reject rows without a usable team identity",
                 int(invalid.sum()), before, before-int(invalid.sum()))
    valid = all_teams.loc[~invalid].copy()
    inventory = (valid.groupby(["noc_code", "team_text_clean"], as_index=False)
                 .agg(games_count=("games_year", "nunique"),
                      games_years=("games_year", lambda s: ", ".join(map(str, sorted(pd.to_numeric(s, errors="coerce").dropna().astype(int).unique()))))))
    inventory = inventory.sort_values(["noc_code", "team_text_clean"]).reset_index(drop=True)
    inventory.to_csv(interim / "team_inventory.csv", index=False, encoding="utf-8")
    return inventory


def build_team_mapping() -> pd.DataFrame:
    interim = _path("interim", "data/interim")
    inventory = build_team_inventory()
    crosswalk_path = interim / "country_crosswalk.csv"
    if not crosswalk_path.exists():
        raise FileNotFoundError(crosswalk_path)
    crosswalk = pd.read_csv(crosswalk_path, dtype="string")
    needed = {"cioc", "cca3"}
    if not needed.issubset(crosswalk.columns):
        raise ValueError(f"country_crosswalk.csv must contain {sorted(needed)}")
    for col in ["cioc", "cca3"]:
        crosswalk[col] = crosswalk[col].str.strip().str.upper()
    # A crosswalk row without a CIOC code cannot map a team, and a null merge key makes the
    # join ambiguous, so those rows are dropped before the many-to-one check.
    crosswalk = crosswalk.dropna(subset=["cioc"]).copy()
    if crosswalk["cioc"].duplicated().any():
        raise ValueError("Duplicate CIOC codes in country_crosswalk.csv")
    name_col = "country_name" if "country_name" in crosswalk.columns else None
    cols = ["cioc", "cca3"] + ([name_col] if name_col else [])
    mapped = inventory.merge(crosswalk[cols], left_on="noc_code", right_on="cioc", how="left", validate="many_to_one")
    mapped["country_code"] = mapped["cca3"]
    mapped["mapping_type"] = "same"
    mapped["note"] = "Direct NOC-to-CIOC match in country_crosswalk.csv"
    no_match = mapped["cca3"].isna()
    mapped.loc[no_match, ["country_code"]] = pd.NA
    mapped.loc[no_match, "mapping_type"] = "no_current_country"
    mapped.loc[no_match, "note"] = "No direct CIOC match; historical/team case reviewed explicitly"

  
    # Reviewed decisions that the crosswalk cannot make on its own. Ceylon, Formosa and Taiwan
    # are deliberately absent: the reviewed table in data/interim/team_mapping.csv keeps them
    # unmapped, and adding a code here would silently put them into the country-level rankings.
    decisions = {
        "EUA": ("DEU", "successor", "United Team of Germany; reunified Germany"),
        "FRG": ("DEU", "successor", "West Germany; reunified Germany"),
        "GDR": ("DEU", "successor", "East Germany; reunified Germany"),
    }
    for code, (country, kind, note) in decisions.items():
        mask = mapped["noc_code"].eq(code)
        mapped.loc[mask, ["country_code", "mapping_type", "note"]] = [country, kind, note]
    
    no_country = {
        "AHO": "Netherlands Antilles; historical team, no single current-country assignment",
        "AIN": "Individual Neutral Athletes; Olympic designation, not a country",
        "ANZ": "Australasia; combined historical team",
        "BOH": "Bohemia; historical territory without a single current-country assignment under this project rule",
        "BWI": "British West Indies; historical team representing multiple countries",
        "EOR": "Refugee Olympic Team; not a country",
        "EUN": "Unified Team; multi-country Olympic team",
        "IOA": "Independent Olympic Athletes; not a country",
        "IOP": "Independent Olympic Participants; not a country",
        "RAU": "United Arab Republic; historical union of Egypt and Syria, not assigned to one current country",
        "ROC": "Russian Olympic Committee; Olympic designation, not a country",
        "RU1": "Russian Empire; historical state without a single current-country assignment",
        "SCG": "Serbia and Montenegro; predecessor state that split into Serbia and Montenegro",
        "TCH": "Czechoslovakia; predecessor state with multiple successor countries",
        "URS": "Soviet Union; predecessor state with multiple successor countries",
        "YUG": "Yugoslavia/FR Yugoslavia; predecessor state with multiple successor countries",
        "ZZX": "Mixed team; not a single country",
    }
    for code, note in no_country.items():
        mask = mapped["noc_code"].eq(code)
        mapped.loc[mask, ["country_code", "mapping_type", "note"]] = [pd.NA, "no_current_country", note]
    result = mapped.rename(columns={"team_text_clean": "team_original"})[[
        "team_original", "noc_code", "games_years", "country_code", "mapping_type", "note"
    ]].copy()
    if result.duplicated(["team_original", "noc_code"]).any():
        raise ValueError("Duplicate team identity rows in team_mapping.csv")
    result.to_csv(interim / "team_mapping.csv", index=False, encoding="utf-8")
    
    fuzzy_path = interim / "fuzzy_review.csv"
    if not fuzzy_path.exists():
        pd.DataFrame(columns=["team", "candidate", "score", "decision", "reviewer"]).to_csv(fuzzy_path, index=False)
    LOGGER.info("Built team inventory (%d rows) and mapping (%d rows)", len(inventory), len(result))
    return result


# ---------------------------------------------------------------------------
# The cleaning stage (R4) calls these three. They are the contract between
# src/clean.py and the reviewed mapping table in data/interim/team_mapping.csv.
# ---------------------------------------------------------------------------

PARSED_COLUMNS = [
    "games_year", "rank_raw", "team_raw", "team_text_clean", "noc_code",
    "gold", "silver", "bronze", "total_raw", "host_flag", "source_layout",
]

MAPPING_COLUMNS = ["team_original", "noc_code", "games_years", "country_code", "mapping_type", "note"]


def load_parsed_medals(parsed_dir: Path | None = None) -> pd.DataFrame:
    """Stack every parsed per-Games table into one frame, in Games order."""
    interim = _path("interim", "data/interim")
    directory = Path(parsed_dir) if parsed_dir else interim / "medals_parsed"
    files = sorted(directory.glob("games_*.csv"))
    if not files:
        raise FileNotFoundError(f"No games_*.csv files found in {directory}")
    required = set(PARSED_COLUMNS) - {"games_year"}
    frames = []
    for file in files:
        frame = pd.read_csv(file, encoding="utf-8-sig")
        missing = required - set(frame.columns)
        if missing:
            raise ValueError(f"{file.name} missing columns: {sorted(missing)}")
        if "games_year" not in frame.columns:
            frame = frame.assign(games_year=int(file.stem.split("_")[1]))
        frames.append(frame[PARSED_COLUMNS])
    parsed = pd.concat(frames, ignore_index=True)
    parsed["games_year"] = pd.to_numeric(parsed["games_year"], errors="coerce")
    parsed = parsed.dropna(subset=["games_year"]).copy()
    parsed["games_year"] = parsed["games_year"].astype(int)
    # Keep each table's own row order (that order is the published rank order); only make
    # sure the Games themselves are in chronological order.
    parsed = parsed.sort_values("games_year", kind="stable").reset_index(drop=True)
    LOGGER.info("Loaded %d parsed medal rows from %d Games tables", len(parsed), len(files))
    return parsed


def _merge_saved_decisions(generated: pd.DataFrame, mapping_path: Path) -> pd.DataFrame:
    """Combine the decisions generated from sources and config with the saved review file.

    The generated table wins: a decision that config.yaml states explicitly (RAU -> EGY, for
    example) must replace whatever an earlier run saved. Rows that only exist in the saved
    file are kept, so a team the current inventory no longer lists is not silently dropped.
    """
    generated = generated.copy()
    if not Path(mapping_path).exists():
        return generated
    saved = pd.read_csv(mapping_path, dtype="string")
    if saved.empty:
        return generated
    for column in MAPPING_COLUMNS:
        if column not in saved.columns:
            saved[column] = pd.NA
    saved = saved[MAPPING_COLUMNS].copy()
    for column in MAPPING_COLUMNS:
        generated[column] = generated[column].astype("string")
        saved[column] = saved[column].astype("string")

    key = ["team_original", "noc_code"]
    only_saved = saved.merge(generated[key].drop_duplicates(), on=key, how="left", indicator=True)
    only_saved = only_saved.loc[only_saved["_merge"].eq("left_only"), MAPPING_COLUMNS]
    merged = pd.concat([generated[MAPPING_COLUMNS], only_saved], ignore_index=True)
    return merged.drop_duplicates(subset=key, keep="first").reset_index(drop=True)


def _apply_config_decisions(mapping: pd.DataFrame) -> pd.DataFrame:
    """Overlay config.yaml -> cleaning.manual_team_mappings on the mapping."""
    mapping = mapping.copy()
    manual = get("cleaning", "manual_team_mappings") or {}
    for noc, decision in manual.items():
        mask = mapping["noc_code"].astype("string").str.upper().eq(str(noc).upper())
        if not mask.any():
            continue
        mapping.loc[mask, "country_code"] = decision.get("country_code")
        mapping.loc[mask, "mapping_type"] = decision.get("mapping_type", "successor")
        mapping.loc[mask, "note"] = decision.get("note", mapping.loc[mask, "note"])
    mapping.loc[mapping["mapping_type"].astype("string").eq("no_current_country"), "country_code"] = pd.NA
    return mapping


def team_mapping_stage(parsed: pd.DataFrame) -> pd.DataFrame:
    """Return the reviewed team mapping, rebuilt from sources and config, checked against parsed teams."""
    interim = _path("interim", "data/interim")
    mapping_path = interim / "team_mapping.csv"

    generated = build_team_mapping()
    generated = _apply_config_decisions(generated)
    mapping = _merge_saved_decisions(generated, mapping_path)
    mapping = _apply_config_decisions(mapping)
    mapping[MAPPING_COLUMNS].to_csv(mapping_path, index=False, encoding="utf-8")

    parsed_teams = set(parsed["team_text_clean"].astype("string").str.strip().dropna())
    known = set(mapping["team_original"].dropna())
    unmatched = sorted(parsed_teams - known)
    if unmatched:
        LOGGER.warning("Parsed teams with no reviewed mapping row: %s", unmatched)
    LOGGER.info(
        "Team mapping: %d reviewed teams, %d parsed teams, %d without a mapping",
        len(mapping), len(parsed_teams), len(unmatched),
    )
    return mapping.reset_index(drop=True)


def apply_team_mapping(df: pd.DataFrame, mapping: pd.DataFrame,
                       noc_col: str = "noc_code", team_col: str = "team_clean") -> pd.DataFrame:
    """Attach country_code and mapping_type from the reviewed table.

    Exact match on (team name, NOC code) first, then team name alone, then NOC code alone
    when that code maps to a single decision. Anything still unmatched is kept and labelled
    ``no_current_country`` with an empty code: a team is never dropped and a country is
    never guessed.
    """
    keys = mapping[["team_original", "noc_code", "country_code", "mapping_type"]].copy()
    keys["team_original"] = keys["team_original"].astype("string").str.strip()
    keys["noc_code"] = keys["noc_code"].astype("string").str.strip().str.upper()

    out = df.copy()
    out["_team_key"] = out[team_col].astype("string").str.strip()
    out["_noc_key"] = out[noc_col].astype("string").str.strip().str.upper()
    out["_row"] = range(len(out))

    def _merge(left: pd.DataFrame, right: pd.DataFrame, on: list[str]) -> pd.DataFrame:
        right = right.drop_duplicates(subset=on)
        return left.merge(right, on=on, how="left", suffixes=("", "_map"))

    work = out.merge(
        keys.rename(columns={"team_original": "_team_key", "noc_code": "_noc_key"}),
        on=["_team_key", "_noc_key"], how="left", validate="many_to_one",
    )

    missing = work["mapping_type"].isna()
    if missing.any():
        by_team = keys.drop_duplicates(subset=["team_original"]).rename(columns={"team_original": "_team_key"})
        fill_team = work.loc[missing, ["_team_key"]].merge(by_team[["_team_key", "country_code", "mapping_type"]],
                                                          on="_team_key", how="left")
        work.loc[missing, ["country_code", "mapping_type"]] = fill_team[["country_code", "mapping_type"]].to_numpy()

    missing = work["mapping_type"].isna()
    if missing.any():
        by_noc = keys.drop_duplicates(subset=["noc_code"]).rename(columns={"noc_code": "_noc_key"})
        unique_noc = by_noc[~by_noc["_noc_key"].duplicated(keep=False)]
        fill_noc = work.loc[missing, ["_noc_key"]].merge(unique_noc[["_noc_key", "country_code", "mapping_type"]],
                                                        on="_noc_key", how="left")
        work.loc[missing, ["country_code", "mapping_type"]] = fill_noc[["country_code", "mapping_type"]].to_numpy()

    unmatched = int(work["mapping_type"].isna().sum())
    if unmatched:
        teams = sorted(work.loc[work["mapping_type"].isna(), "_team_key"].dropna().unique())
        LOGGER.warning("Kept %d rows with no reviewed mapping (labelled no_current_country): %s", unmatched, teams[:10])
        work.loc[work["mapping_type"].isna(), "mapping_type"] = "no_current_country"

    work.loc[work["mapping_type"].eq("no_current_country"), "country_code"] = pd.NA
    work["country_code"] = work["country_code"].astype("object")
    work["mapping_type"] = work["mapping_type"].astype("object")

    matched = int((work["mapping_type"] != "no_current_country").sum())
    log_step("Team mapping", "country_code", "MV-6 attach reviewed country_code and mapping_type",
             matched, len(work), len(work))

    work = work.sort_values("_row").drop(columns=["_team_key", "_noc_key", "_row"]).reset_index(drop=True)
    if len(work) != len(df):
        raise ValueError("apply_team_mapping changed the row count")
    return work


def main() -> None:
    result = build_team_mapping()
    print(f"Team mapping written: {len(result)} teams")
    print(result["mapping_type"].value_counts(dropna=False).to_string())


if __name__ == "__main__":
    main()

