"""REST Countries ingestion, flattening and the cioc/cca3 crosswalk (R2, T2.2, T2.3, T2.5)."""

import json
import os
from pathlib import Path
from typing import Any

import pandas as pd

from .config import PROJECT_ROOT, get
from .http_utils import get_json
from .logging_setup import get_logger


LOGGER = get_logger("fetch_restcountries")

CONTRACT_COLUMNS = ["cca3", "cca2", "cioc", "name_common", "name_official", "region", "subregion"]
CROSSWALK_COLUMNS = ["cioc", "cca3", "cca2", "name_common", "name_official", "status", "notes"]

RAW_PATH = PROJECT_ROOT / str(get("paths", "raw")) / "restcountries_all.json"
RAW_V5_PATH = PROJECT_ROOT / str(get("paths", "raw")) / "restcountries_v5_all.json"
INTERIM = PROJECT_ROOT / str(get("paths", "interim"))


class MissingRawDataError(FileNotFoundError):
    """Raised when offline mode needs a saved REST Countries response that does not exist."""


def countries_url(offset: int = 0) -> tuple[str, dict[str, Any]]:
    """Build a bounded v5 list request using documented field projection and pagination."""
    fields = [str(field) for field in get("api", "response_fields")]
    page_size = int(get("api", "page_size"))
    if not 1 <= page_size <= 100:
        raise ValueError("REST Countries free-plan page_size must be between 1 and 100")
    return str(get("api", "base_url")).rstrip("/"), {
        "response_fields": ",".join(fields),
        "limit": page_size,
        "offset": offset,
    }


def output_path(sample_n: int | None = None, name: str = "countries_api") -> Path:
    """Production file, or a separate ``*_sample`` file so sample runs never replace it."""
    suffix = "" if sample_n is None else "_sample"
    return INTERIM / f"{name}{suffix}.csv"


def _clean_code(value: Any) -> Any:
    if value is None:
        return pd.NA
    text = str(value).strip()
    return text if text else pd.NA


def _country_records(payload: Any) -> list[dict[str, Any]]:
    """Read the v5 envelope or a previously saved v3 list into one country-record list."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and payload.get("errors"):
        raise MissingRawDataError(
            f"Saved REST Countries response contains API errors: {payload['errors']}. "
            "Preserve the old raw file, set RESTCOUNTRIES_API_KEY, then run "
            "`python -m src.pipeline --download --stage ingest` to create the v5 snapshot."
        )
    if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
        data = payload["data"]
        if data.get("_demo"):
            raise MissingRawDataError("REST Countries demo responses are samples, not a full dataset")
        records = data.get("objects")
        if isinstance(records, list):
            return records
    raise ValueError("Expected a country list or REST Countries v5 data.objects response")


def flatten_countries(payload: Any) -> pd.DataFrame:
    """Flatten v3/v5 country records into the project contract without filling missing values."""
    records = _country_records(payload)
    rows = []
    for item in records:
        name = item.get("names") or item.get("name") or {}
        codes = item.get("codes") or {}
        rows.append({
            "cca3": _clean_code(codes.get("alpha_3", item.get("cca3"))),
            "cca2": _clean_code(codes.get("alpha_2", item.get("cca2"))),
            "cioc": _clean_code(codes.get("cioc", item.get("cioc"))),
            "name_common": _clean_code(name.get("common")),
            "name_official": _clean_code(name.get("official")),
            "region": _clean_code(item.get("region")),
            "subregion": _clean_code(item.get("subregion")),
        })
    frame = pd.DataFrame(rows, columns=CONTRACT_COLUMNS)
    missing_count = int(frame["cca3"].isna().sum())
    if missing_count:
        missing_names = frame.loc[frame["cca3"].isna(), "name_common"].dropna().tolist()
        LOGGER.warning(
            "Excluded %d REST Countries records without a real cca3 code: %s",
            missing_count,
            ", ".join(str(name) for name in missing_names),
        )
        frame = frame.loc[frame["cca3"].notna()].copy()
    verify_cca3_unique(frame)
    return frame.sort_values("cca3").reset_index(drop=True)


def write_missing_cca3_rejected(payload: Any, sample_n: int | None = None) -> int:
    """Record v5 entities without a real alpha-3 code instead of silently losing rows."""
    if sample_n is not None:
        return 0
    records = _country_records(payload)
    rejected = []
    for record in records:
        codes = record.get("codes") or {}
        cca3 = codes.get("alpha_3", record.get("cca3"))
        if not str(cca3 or "").strip():
            names = record.get("names") or record.get("name") or {}
            rejected.append({
                "name_common": _clean_code(names.get("common")),
                "name_official": _clean_code(names.get("official")),
                "reject_reason": "missing real ISO 3166-1 alpha-3 cca3 code",
            })
    if rejected:
        rejected_dir = PROJECT_ROOT / str(get("paths", "rejected"))
        rejected_dir.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rejected).to_csv(
            rejected_dir / "countries_api_rejected.csv",
            index=False,
            encoding="utf-8",
        )
    return len(rejected)


def verify_cca3_unique(frame: pd.DataFrame) -> None:
    """cca3 must be present and unique; anything else is a hard failure."""
    if frame["cca3"].isna().any():
        raise ValueError(f"{int(frame['cca3'].isna().sum())} countries have no cca3 code")
    duplicated = sorted(frame.loc[frame["cca3"].duplicated(keep=False), "cca3"].unique())
    if duplicated:
        raise ValueError(f"cca3 is not unique; duplicated codes: {duplicated}")


def build_crosswalk(countries: pd.DataFrame) -> pd.DataFrame:
    """cioc <-> cca3 <-> names reference table with an explicit status per row.

    status: ``ok`` | ``missing_cioc`` (no IOC code in the API; never guessed from cca3)
    | ``duplicate_cioc`` (the same cioc appears on several cca3 rows; ambiguous).
    """
    table = countries[["cioc", "cca3", "cca2", "name_common", "name_official"]].copy()
    table["status"] = "ok"
    table["notes"] = ""
    missing = table["cioc"].isna()
    table.loc[missing, "status"] = "missing_cioc"
    table.loc[missing, "notes"] = "REST Countries has no cioc for this country; not inferred"
    duplicated = table["cioc"].notna() & table["cioc"].duplicated(keep=False)
    table.loc[duplicated, "status"] = "duplicate_cioc"
    table.loc[duplicated, "notes"] = "cioc shared by several cca3 codes; needs manual decision by R4"
    return table[CROSSWALK_COLUMNS].sort_values(["status", "cioc", "cca3"], na_position="last").reset_index(drop=True)


def unresolved_codes(codes: pd.Series, countries: pd.DataFrame, code_system: str = "cca3") -> list[str]:
    """Distinct non-missing codes that the REST Countries table cannot resolve (no guessing)."""
    known = set(countries[code_system].dropna())
    return sorted({str(code) for code in codes.dropna() if str(code) not in known})


def _unmatched_scraped_nocs(crosswalk: pd.DataFrame) -> list[tuple[str, list[str]]] | None:
    """Return explicit parsed NOC codes absent from cioc, with observed Games years."""
    parsed_dir = PROJECT_ROOT / str(get("paths", "interim")) / "medals_parsed"
    if not parsed_dir.exists():
        LOGGER.info("Scraped NOC cross-check skipped: %s is absent", parsed_dir)
        return None
    files = sorted(parsed_dir.glob("*.csv"))
    if not files:
        LOGGER.info("Scraped NOC cross-check skipped: no per-Games CSV files in %s", parsed_dir)
        return None

    known_codes = {str(code) for code in crosswalk["cioc"].dropna()}
    years_by_code: dict[str, set[str]] = {}
    for path in files:
        frame = pd.read_csv(path, dtype=str)
        if not {"noc_code", "games_year"}.issubset(frame.columns):
            LOGGER.warning("Skipping NOC cross-check for %s: required columns are missing", path.name)
            continue
        rows = frame.loc[frame["noc_code"].notna(), ["noc_code", "games_year"]]
        for code, year in rows.itertuples(index=False, name=None):
            code_text = str(code).strip()
            if code_text and code_text not in known_codes:
                years_by_code.setdefault(code_text, set()).add(str(year))
    return [
        (code, sorted(years, key=int))
        for code, years in sorted(years_by_code.items())
    ]


def write_crosswalk_report(crosswalk: pd.DataFrame, path: Path | None = None) -> Path:
    """Write a short markdown summary of missing/duplicated codes next to the other reports."""
    path = path or PROJECT_ROOT / str(get("paths", "reports")) / "country_crosswalk_report.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    counts = crosswalk["status"].value_counts().to_dict()
    lines = ["# Country Crosswalk Report", "",
             f"Rows: {len(crosswalk)}; " + ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())), ""]
    for status, title in [("missing_cioc", "Countries without cioc"), ("duplicate_cioc", "Duplicated cioc")]:
        part = crosswalk.loc[crosswalk["status"] == status]
        lines += [f"## {title} ({len(part)})", ""]
        lines += [f"- {row.cca3} ({row.name_common})" for row in part.itertuples()] or ["- none"]
        lines.append("")
    lines += ["Historical IOC codes (e.g. URS, GDR, EUN) are not in the API; R4 maps those in `team_mapping.csv`.", ""]
    lines += [
        "## Scraped NOC codes not found in cioc",
        "",
        "Informational comparison of explicit `noc_code` values in parsed medal files; no code is inferred or mapped.",
        "",
    ]
    unmatched_nocs = _unmatched_scraped_nocs(crosswalk)
    if unmatched_nocs is None:
        lines.append("- Cross-check unavailable: `data/interim/medals_parsed/` is absent or empty.")
    elif unmatched_nocs:
        lines.extend(f"- {code}: {', '.join(years)}" for code, years in unmatched_nocs)
    else:
        lines.append("- None found.")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def fetch_restcountries(offline: bool = False, download: bool = False,
                        sample_n: int | None = None, **_: Any) -> pd.DataFrame:
    """Fetch (or reuse) the raw response, write ``countries_api.csv`` and the crosswalk.

    The full response is always stored raw. ``sample_n`` only limits the interim output, which then
    goes to ``countries_api_sample.csv`` so the production file is never replaced.
    """
    if download:
        key_name = str(get("api", "api_key_env"))
        api_key = os.environ.get(key_name)
        if not api_key:
            raise MissingRawDataError(
                f"REST Countries v5 requires an API key. Set {key_name} in the environment, "
                "then rerun `python -m src.pipeline --download --stage ingest`."
            )
        # A sample download writes its own raw file so the production snapshot is never
        # replaced and the sample can be re-run at the defense.
        raw_path = RAW_V5_PATH if sample_n is None else RAW_V5_PATH.with_name(
            f"{RAW_V5_PATH.stem}_sample{sample_n}{RAW_V5_PATH.suffix}"
        )
        if sample_n is None and RAW_V5_PATH.exists():
            raise MissingRawDataError(
                f"Refusing to overwrite saved raw data: {RAW_V5_PATH}. Preserve it and choose a new raw filename first."
            )
        url, first_params = countries_url(0)
        headers = {"Authorization": f"Bearer {api_key}"}
        records: list[dict[str, Any]] = []
        total: int | None = None
        offset = 0
        while True:
            params = dict(first_params)
            params["offset"] = offset
            page = get_json(url, params=params, headers=headers)
            if not isinstance(page, dict) or not isinstance(page.get("data"), dict):
                raise MissingRawDataError("REST Countries v5 returned an unexpected response envelope")
            page_data = page["data"]
            if page_data.get("_demo"):
                raise MissingRawDataError("REST Countries demo response is partial; use a full API key")
            page_records = page_data.get("objects")
            metadata = page_data.get("meta")
            if not isinstance(page_records, list) or not isinstance(metadata, dict):
                raise MissingRawDataError("REST Countries v5 response is missing objects or pagination metadata")
            if total is None:
                total = int(metadata["total"])
            records.extend(page_records)
            offset += len(page_records)
            if not metadata.get("more", False):
                break
            if not page_records:
                raise MissingRawDataError("REST Countries v5 pagination returned an empty page before completion")
        if total != len(records):
            raise MissingRawDataError(
                f"REST Countries pagination was incomplete: received {len(records)} of {total} records"
            )
        payload = {"data": {"objects": records, "meta": {"total": total, "count": total}}}
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        from .http_utils import utc_now
        from .manifest import register_file

        register_file(
            raw_path,
            url,
            utc_now(),
            total,
            "Paginated REST Countries v5 country list; raw file is a combined source response",
        )
    elif RAW_V5_PATH.exists():
        LOGGER.info("Using saved raw REST Countries v5 response %s", RAW_V5_PATH)
        payload = json.loads(RAW_V5_PATH.read_text(encoding="utf-8"))
    elif RAW_PATH.exists():
        LOGGER.info("Using saved raw REST Countries response %s", RAW_PATH)
        payload = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    else:
        raise MissingRawDataError(
            f"Offline mode has no saved REST Countries response. Expected {RAW_V5_PATH}. "
            "Run `python -m src.pipeline --download --stage ingest` after setting RESTCOUNTRIES_API_KEY."
        )
    write_missing_cca3_rejected(payload, sample_n)
    countries = flatten_countries(payload)
    LOGGER.info("Flattened %d countries; %d without cioc", len(countries), int(countries["cioc"].isna().sum()))
    crosswalk = build_crosswalk(countries)
    if sample_n is not None:
        countries = countries.iloc[:sample_n].copy()
        crosswalk = build_crosswalk(countries)
    INTERIM.mkdir(parents=True, exist_ok=True)
    countries.to_csv(output_path(sample_n), index=False, encoding="utf-8")
    crosswalk.to_csv(output_path(sample_n, "country_crosswalk"), index=False, encoding="utf-8")
    if sample_n is None:
        write_crosswalk_report(crosswalk)
    unresolved = crosswalk.loc[crosswalk["status"] != "ok"]
    LOGGER.info("Wrote %s (%d rows); crosswalk has %d unresolved rows",
                output_path(sample_n), len(countries), len(unresolved))
    return countries

