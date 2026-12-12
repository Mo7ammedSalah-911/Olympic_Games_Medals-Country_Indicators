"""Verify the Project 7 contract and write a machine-readable defense audit."""

from pathlib import Path
import csv
import json
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.config import PROJECT_ROOT, get
from src.manifest import verify_manifest


def exists(name: str, nonempty: bool = True) -> bool:
    """Check a required project path and, optionally, require real content."""
    path = PROJECT_ROOT / name
    if not path.exists():
        return False
    if nonempty and path.is_file():
        return path.stat().st_size > 0
    return True


def check(name: str, condition: bool, detail: str) -> tuple[str, bool, str]:
    """Return one verification row for a stable report and console output."""
    return name, bool(condition), detail


def run() -> int:
    """Run all Project 7 contract checks and return a process exit status."""
    checks = []
    required_files = [
        "README.md", "requirements.txt", "config.yaml", "schedule.md",
        "data/raw/MANIFEST.csv", "data/interim/games_index.csv",
        "data/interim/wb_population_raw.csv", "data/interim/wb_gdp_raw.csv",
        "data/interim/wb_population_clean_wide.csv",
        "data/interim/wb_gdp_clean_wide.csv",
        "data/interim/medals_clean.csv",
        "data/interim/team_mapping.csv", "data/interim/fuzzy_review.csv",
        "data/interim/indicators_long.csv", "data/interim/medals_stacked.csv",
        "reports/row_counts.csv", "reports/cleaning_reconciliation.csv",
        "reports/validation_report.md",
        "reports/cleaning_changelog.csv", "reports/decisions.md",
        "reports/scraping_report.md", "reports/text_processing_report.md",
        "reports/visualization_notes.md",
        "schedule.md", "logs/pipeline.log",
    ]
    for name in required_files:
        checks.append(check(f"required file: {name}", exists(name), "non-empty file exists"))

    html = list((PROJECT_ROOT / "data/raw/wikipedia").glob("*_medal_table.html"))
    checks.append(check("Wikipedia cached HTML count", len(html) > 0,
                        f"{len(html)} cached HTML pages"))

    raw_api = PROJECT_ROOT / "data/raw/restcountries_v5_all.json"
    if not raw_api.exists():
        raw_api = PROJECT_ROOT / "data/raw/restcountries_all.json"
    api_usable = False
    api_records = 0
    if raw_api.exists():
        payload = json.loads(raw_api.read_text(encoding="utf-8"))
        if isinstance(payload, list):
            records = payload
        elif isinstance(payload, dict) and isinstance(payload.get("data"), dict):
            records = payload["data"].get("objects")
            api_usable = not bool(payload["data"].get("_demo"))
        else:
            records = None
        api_usable = api_usable or isinstance(payload, list)
        api_records = len(records) if isinstance(records, list) and api_usable else 0
    checks.append(check("REST Countries real API response",
                        api_usable,
                        f"saved raw response contains {api_records} country records"))
    try:
        verify_manifest()
        checks.append(check("raw manifest verification", True, "all latest registered hashes match"))
    except (OSError, ValueError) as error:
        checks.append(check("raw manifest verification", False, str(error)))

    countries_api = PROJECT_ROOT / "data/interim/countries_api.csv"
    crosswalk = PROJECT_ROOT / "data/interim/country_crosswalk.csv"
    checks.append(check("countries_api.csv", exists("data/interim/countries_api.csv"),
                        "required R2 country gate"))
    checks.append(check("country_crosswalk.csv", exists("data/interim/country_crosswalk.csv"),
                        "required R2 crosswalk gate"))

    stacked = PROJECT_ROOT / "data/interim/medals_stacked.csv"
    if stacked.exists():
        medals = pd.read_csv(stacked)
        checks.append(check("stacked medals contract",
                            {"held_year", "total_calc", "indicator_available"} <= set(medals.columns),
                            f"{len(medals)} stacked medal rows"))
    else:
        checks.append(check("stacked medals contract", False, "medals_stacked.csv missing"))

    final = PROJECT_ROOT / "data/final/medals_by_games_team.csv"
    checks.append(check("integrated final table", exists("data/final/medals_by_games_team.csv"),
                        "requires a real REST Countries country gate"))
    for name in [
        "egypt_case_study.csv", "efficiency_ranking.csv", "data_dictionary.csv",
    ]:
        checks.append(check(f"final: {name}",
                            exists(f"data/final/{name}"),
                            "non-empty final artifact"))

    row_counts = PROJECT_ROOT / "reports/row_counts.csv"
    if row_counts.exists():
        counts = pd.read_csv(row_counts)
        difference_ok = "difference" in counts and int(counts["difference"].fillna(1).ne(0).sum()) == 0
        checks.append(check("every row-count difference is zero",
                            difference_ok,
                            counts.to_string(index=False) if len(counts) else "no rows"))
    else:
        checks.append(check("every row-count difference is zero", False, "row_counts.csv missing"))

    figure_names = [
        "figure_4_egypt_medals.png",
        "figure_5_medals_vs_gdp.png",
        "figure_6_top15_medals_per_million.png",
        "figure_1_missingness_before_after.png",
        "figure_2_population_before_after.png",
        "figure_3_merge_counts.png",
    ]
    for name in figure_names:
        checks.append(check(f"PNG: {name}",
                            exists(f"reports/figures/{name}"),
                            "PNG exists and is non-empty"))
    actual_pngs = {
        path.name for path in (PROJECT_ROOT / "reports" / "figures").glob("*.png")
    }
    checks.append(check(
        "exactly six required figure PNGs",
        actual_pngs == set(figure_names),
        f"found {len(actual_pngs)} PNG files",
    ))

    validation_report = PROJECT_ROOT / "reports" / "validation_report.md"
    if validation_report.exists():
        validation_text = validation_report.read_text(encoding="utf-8")
        validation_ok = "SKIPPED" not in validation_text and "FAILED" not in validation_text
        checks.append(check("validation has no skips or failures", validation_ok, "validation report inspected"))
    else:
        checks.append(check("validation has no skips or failures", False, "validation report missing"))

    mapping = PROJECT_ROOT / "data/interim/team_mapping.csv"
    if mapping.exists():
        teams = pd.read_csv(mapping)
        required_nocs = {"URS", "EUN", "ROC", "GDR", "FRG", "EUA", "RAU"}
        observed = set(teams["noc_code"].dropna().astype(str))
        checks.append(check("historical team mapping inventory",
                            required_nocs.issubset(observed),
                            f"observed {len(observed)} explicit NOC codes"))
    else:
        checks.append(check("historical team mapping inventory", False, "team_mapping.csv missing"))

    lines = ["# Final Project 7 Verification", "",
             "| Item | Result | Evidence |", "|---|---|---|"]
    failures = 0
    for name, passed, detail in checks:
        result = "PASS" if passed else "FAIL"
        if not passed:
            failures += 1
        safe_detail = str(detail).replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {name} | {result} | {safe_detail} |")
    lines += ["", f"Summary: {len(checks) - failures} PASS, {failures} FAIL.", ""]

    report = PROJECT_ROOT / "reports/final_verification.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(f"{'PASS' if passed else 'FAIL'} | {name} | {detail}"
                    for name, passed, detail in checks))
    print(f"SUMMARY | PASS={len(checks) - failures} FAIL={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(run())
