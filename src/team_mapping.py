"""Build and apply exact, reviewable mappings from Olympic teams to countries."""

from pathlib import Path

import pandas as pd
from difflib import get_close_matches, SequenceMatcher

from .config import PROJECT_ROOT, get
from .integrate import MissingDependencyError
from .logging_setup import get_logger


LOGGER = get_logger("team_mapping")
MAPPING_COLUMNS = [
    "team_original", "noc_code", "games_years", "country_code", "mapping_type", "note"
]


def _interim_path(name: str) -> Path:
    """Resolve an interim file from config so stages agree on the same contract paths."""
    return PROJECT_ROOT / str(get("paths", "interim")) / name


def load_parsed_medals() -> pd.DataFrame:
    """Load every parsed Games table because mapping decisions must cover the full inventory."""
    parsed_dir = _interim_path("medals_parsed")
    files = sorted(parsed_dir.glob("games_*.csv"))
    if not files:
        raise MissingDependencyError(f"No parsed Games files found in {parsed_dir}")
    frames = [pd.read_csv(path, dtype={"noc_code": "string"}) for path in files]
    return pd.concat(frames, ignore_index=True)


def build_team_inventory(medals: pd.DataFrame | None = None) -> pd.DataFrame:
    """Summarize exact team/NOC pairs so every observed label can receive one explicit mapping row."""
    if medals is None:
        medals = load_parsed_medals()
    required = {"games_year", "team_text_clean", "noc_code"}
    missing = required.difference(medals.columns)
    if missing:
        raise KeyError(f"Parsed medals are missing columns: {sorted(missing)}")
    frame = medals.copy()
    frame["games_year"] = pd.to_numeric(frame["games_year"], errors="coerce")
    frame["team_text_clean"] = frame["team_text_clean"].fillna("").astype(str).str.strip()
    frame["noc_code"] = frame["noc_code"].fillna("").astype(str).str.strip()
    inventory = frame.groupby(
        ["team_text_clean", "noc_code"], dropna=False, as_index=False
    ).agg(
        row_count=("games_year", "size"),
        games_years=("games_year", lambda values: ", ".join(
            str(int(value)) for value in sorted(values.dropna().unique())
        )),
    )
    return inventory.rename(columns={"team_text_clean": "team_original"})


def build_team_mapping(
    inventory: pd.DataFrame | None = None,
    crosswalk: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Use only exact, unique IOC-to-country crosswalk entries; ambiguous history stays unmapped."""
    if inventory is None:
        inventory = build_team_inventory()
    if crosswalk is None:
        crosswalk_path = _interim_path("country_crosswalk.csv")
        if crosswalk_path.exists():
            crosswalk = pd.read_csv(crosswalk_path, dtype="string")
    usable: dict[str, str] = {}
    if crosswalk is not None and {"cioc", "cca3", "status"}.issubset(crosswalk.columns):
        accepted = crosswalk.loc[crosswalk["status"].eq("ok"), ["cioc", "cca3"]].dropna()
        counts = accepted["cioc"].value_counts()
        usable = {
            str(row.cioc): str(row.cca3)
            for row in accepted.itertuples(index=False)
            if counts.get(row.cioc, 0) == 1
        }

    rows = []
    for row in inventory.itertuples(index=False):
        noc_code = str(row.noc_code or "").strip()
        country_code = usable.get(noc_code)
        manual = get("cleaning", "manual_team_mappings", default={}).get(noc_code)
        no_successor = noc_code in set(get("cleaning", "no_current_country_nocs", default=[]))
        if manual:
            country_code = str(manual["country_code"])
            mapping_type = str(manual["mapping_type"])
            note = str(manual["note"])
        elif no_successor:
            country_code = None
            mapping_type = "no_current_country"
            note = "Ambiguous historical team; no single current successor country is assigned"
        elif country_code:
            mapping_type = "same"
            note = "Exact unique cioc-to-cca3 crosswalk match"
        else:
            mapping_type = "no_current_country"
            note = (
                "No country crosswalk available; mapping not inferred"
                if crosswalk is None
                else "No exact unique REST Countries cioc match; successor not inferred"
            )
        rows.append({
            "team_original": row.team_original,
            "noc_code": noc_code or pd.NA,
            "games_years": row.games_years,
            "country_code": country_code,
            "mapping_type": mapping_type,
            "note": note,
        })
    return pd.DataFrame(rows, columns=MAPPING_COLUMNS)


def _merge_saved_decisions(
    generated: pd.DataFrame,
    mapping_path: Path,
) -> pd.DataFrame:
    """Keep reviewed rows intact while adding newly observed teams from exact references."""
    if not mapping_path.exists():
        return generated
    saved = pd.read_csv(mapping_path, dtype="string")
    missing = set(MAPPING_COLUMNS).difference(saved.columns)
    if missing:
        raise ValueError(f"Saved team_mapping.csv is missing columns: {sorted(missing)}")
    keys = ["team_original", "noc_code"]
    if saved.duplicated(keys, keep=False).any():
        raise ValueError("team_mapping.csv must have one row per team_original/noc_code pair")
    generated_keys = generated[keys].fillna("").apply(tuple, axis=1)
    saved_keys = saved[keys].fillna("").apply(tuple, axis=1)
    additions = generated.loc[~generated_keys.isin(set(saved_keys))]

    provisional = saved["note"].fillna("").str.startswith(
        "No country crosswalk available; mapping not inferred"
    )
    if provisional.any() and generated["country_code"].notna().any():
        generated_by_key = generated.set_index(keys)
        for index in saved.index[provisional]:
            key = tuple(saved.loc[index, keys].fillna(""))
            if key in generated_by_key.index:
                replacement = generated_by_key.loc[key]
                for column in MAPPING_COLUMNS:
                    if column in keys:
                        continue
                    saved.at[index, column] = replacement[column]
    manual_codes = set(get("cleaning", "manual_team_mappings", default={}))
    saved_lookup = {key: index for index, key in saved_keys.items()}
    for row in generated.loc[generated["noc_code"].isin(manual_codes)].itertuples(index=False):
        key = (row.team_original, row.noc_code)
        if key in saved_lookup:
            index = saved_lookup[key]
            saved.loc[index, ["country_code", "mapping_type", "note"]] = [
                row.country_code, row.mapping_type, row.note
            ]
    result = pd.concat([saved, additions], ignore_index=True) if not additions.empty else saved
    return result[MAPPING_COLUMNS]


def team_mapping_stage(
    parsed: pd.DataFrame | None = None,
    output_dir: Path | None = None,
    crosswalk_path: Path | None = None,
) -> pd.DataFrame:
    """Persist the mapping table once so downstream cleaning and integration share decisions."""
    crosswalk_path = crosswalk_path or _interim_path("country_crosswalk.csv")
    if not crosswalk_path.exists():
        raise MissingDependencyError(
            f"Country crosswalk is missing: {crosswalk_path}. "
            "Run `python -m src.pipeline --download --stage ingest` with network access."
        )
    inventory = build_team_inventory(parsed)
    output_dir = output_dir or _interim_path("")
    mapping_path = output_dir / "team_mapping.csv"
    crosswalk = pd.read_csv(crosswalk_path, dtype="string")
    mapping = build_team_mapping(inventory, crosswalk)
    mapping = _merge_saved_decisions(mapping, mapping_path)
    mapping_path.parent.mkdir(parents=True, exist_ok=True)
    mapping.to_csv(mapping_path, index=False, encoding="utf-8")
    LOGGER.info("Wrote %d team mapping rows to %s", len(mapping), mapping_path)
    write_fuzzy_review(inventory, output_dir / "fuzzy_review.csv")
    return mapping


def write_fuzzy_review(inventory: pd.DataFrame, output: Path | None = None) -> pd.DataFrame:
    """Write thresholded name candidates for human review instead of accepting fuzzy guesses."""
    output = output or _interim_path("fuzzy_review.csv")
    threshold = int(get("thresholds", "fuzzy_threshold"))
    candidates = []
    reference_path = PROJECT_ROOT / str(get("paths", "reference")) / "noc_code_crosswalk.csv"
    if reference_path.exists():
        reference = pd.read_csv(reference_path)
        names = reference["team_name"].dropna().astype(str).tolist()
    else:
        names = []
    rows = []
    for team in inventory["team_original"].dropna().astype(str).unique():
        close = get_close_matches(team, names, n=3, cutoff=threshold / 100)
        for candidate in close:
            score = round(SequenceMatcher(None, team.casefold(), candidate.casefold()).ratio() * 100, 2)
            if score >= 100:
                continue
            rows.append({
                "team": team,
                "candidate": candidate,
                "score": score,
                "decision": "pending",
                "reviewer": "unassigned",
            })
    review = pd.DataFrame(rows, columns=["team", "candidate", "score", "decision", "reviewer"])
    output.parent.mkdir(parents=True, exist_ok=True)
    review.to_csv(output, index=False, encoding="utf-8")
    LOGGER.info("Wrote %d fuzzy review candidates at threshold %d", len(review), threshold)
    return review


def apply_team_mapping(
    medals: pd.DataFrame,
    mapping: pd.DataFrame | None = None,
    noc_col: str = "noc_code",
    team_col: str = "team_clean",
) -> pd.DataFrame:
    """Left-join exact team/NOC decisions while retaining every medal row."""
    if mapping is None:
        mapping_path = _interim_path("team_mapping.csv")
        if not mapping_path.exists():
            raise MissingDependencyError(f"Team mapping is missing: {mapping_path}")
        mapping = pd.read_csv(mapping_path, dtype="string")
    if noc_col not in medals or team_col not in medals:
        raise KeyError(f"Medals must contain mapping keys {noc_col!r} and {team_col!r}")
    result = medals.copy()
    keys = [noc_col, team_col]
    lookup = mapping[["noc_code", "team_original", "country_code", "mapping_type"]].rename(
        columns={"noc_code": noc_col, "team_original": team_col}
    )
    mapped = result.merge(
        lookup[keys + ["country_code", "mapping_type"]],
        how="left",
        on=keys,
        validate="many_to_one",
    )
    if len(mapped) != len(result):
        raise ValueError(f"Team mapping changed medal row count from {len(result)} to {len(mapped)}")
    if mapped["mapping_type"].isna().any():
        examples = mapped.loc[mapped["mapping_type"].isna(), keys].drop_duplicates().head(5)
        raise ValueError(f"Some medal teams have no mapping row: {examples.to_dict('records')}")
    return mapped
