"""Check the real integrated final dataset and write a concise machine-generated report."""

import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import PROJECT_ROOT


def count_rejected_total_raw(stacked: pd.DataFrame) -> tuple[int, pd.DataFrame]:
    """Count rows where the scraped total differs from the computed medal sum."""
    required = {"gold", "silver", "bronze", "total_raw"}
    if not required.issubset(stacked.columns):
        return 0, pd.DataFrame()
    raw = pd.to_numeric(stacked["total_raw"], errors="coerce")
    calculated = (
        pd.to_numeric(stacked["gold"], errors="coerce")
        + pd.to_numeric(stacked["silver"], errors="coerce")
        + pd.to_numeric(stacked["bronze"], errors="coerce")
    )
    failures = stacked.loc[raw.notna() & calculated.notna() & raw.ne(calculated)]
    return len(failures), failures


def main() -> Path:
    """Write final-data completeness evidence or a clear external-blocker report."""
    final_path = PROJECT_ROOT / "data/final/medals_by_games_team.csv"
    stacked_path = PROJECT_ROOT / "data/interim/medals_stacked.csv"
    parsed_dir = PROJECT_ROOT / "data/interim/medals_parsed"
    clean_path = PROJECT_ROOT / "data/interim/medals_clean.csv"
    lines = ["# Final Data Check", ""]

    if not final_path.exists():
        lines += [
            "## Status",
            "FAIL: `data/final/medals_by_games_team.csv` does not exist.",
            "The run stopped at R2 integration because real REST Countries country data is unavailable.",
            "",
        ]
    else:
        final = pd.read_csv(final_path)
        lines += [
            "## Final dataset",
            f"- Rows: {len(final)}",
            f"- Columns: {len(final.columns)}",
            f"- Column list: {', '.join(final.columns)}",
            "",
            "### Dtypes",
            "",
        ]
        lines.extend(f"- `{column}`: `{dtype}`" for column, dtype in final.dtypes.items())
        lines.append("")
        if "games_year" in final:
            counts = final["games_year"].value_counts().sort_index()
            lines += ["### Rows per Games year", ""]
            lines.extend(f"- {int(year)}: {int(count)}" for year, count in counts.items())
            lines.append("")
        lines += ["### Missing values", ""]
        for column in final.columns:
            count = int(final[column].isna().sum())
            percent = count / len(final) * 100 if len(final) else 0.0
            lines.append(f"- `{column}`: {count} ({percent:.2f}%)")
        lines += [
            "",
            "Missing population/GDP values are expected before 1960 because World Bank coverage "
            "starts later; missing country details occur on rows without a mapped current country.",
        ]
        if "country_code" in final:
            has_code = int(final["country_code"].notna().sum())
            no_code = int(final["country_code"].isna().sum())
            no_current = (
                int(final["mapping_type"].eq("no_current_country").sum())
                if "mapping_type" in final else 0
            )
            lines += [
                "",
                "## Country mapping",
                f"- Rows with country_code: {has_code}",
                f"- Rows without country_code: {no_code}",
                f"- Rows mapped as no_current_country: {no_current}",
            ]
        if "egypt_case_study.csv".endswith(".csv"):
            egypt_path = PROJECT_ROOT / "data/final/egypt_case_study.csv"
            if egypt_path.exists():
                egypt = pd.read_csv(egypt_path)
                lines += ["", "## Egypt", f"- Egypt rows: {len(egypt)}",
                          f"- Egypt Games: {egypt['games_year'].nunique() if 'games_year' in egypt else 0}"]
        lines += ["", "## First 10 rows", "",
                  final.head(10).to_csv(index=False).rstrip(), "",
                  "## Random sample of 5 rows", "",
                  final.sample(n=min(5, len(final)), random_state=7).to_csv(index=False).rstrip(), ""]

    if stacked_path.exists():
        stacked = pd.read_csv(stacked_path)
        failures, failed_rows = count_rejected_total_raw(stacked)
        total_calc_failures = 0
        if {"total_calc", "gold", "silver", "bronze"}.issubset(stacked.columns):
            calculated = (
                pd.to_numeric(stacked["gold"], errors="coerce")
                + pd.to_numeric(stacked["silver"], errors="coerce")
                + pd.to_numeric(stacked["bronze"], errors="coerce")
            )
            total_calc_failures = int(
                pd.to_numeric(stacked["total_calc"], errors="coerce").ne(calculated).sum()
            )
        lines += [
            "",
            "## Stacked medal checks",
            f"- Stacked rows: {len(stacked)}",
            f"- `total_calc` = gold+silver+bronze mismatches: {total_calc_failures}",
            f"- `total_raw` vs calculated medal sum mismatches: {failures}",
            f"- Duplicate (games_year, team_original): "
            f"{int(stacked.duplicated(['games_year', 'team_original']).sum()) if {'games_year','team_original'} <= set(stacked) else 'not checkable'}",
            "",
        ]
    else:
        lines += ["", "## Stacked medal checks", "- FAIL: stacked table is missing.", ""]

    parsed_count = sum(len(pd.read_csv(path)) for path in sorted(parsed_dir.glob("games_*.csv")))
    clean_count = len(pd.read_csv(clean_path)) if clean_path.exists() else "missing"
    rejected_count = 0
    rejected_path = PROJECT_ROOT / "data/rejected/medals_clean_rejected.csv"
    if rejected_path.exists():
        rejected_count = len(pd.read_csv(rejected_path))
    final_count = len(pd.read_csv(final_path)) if final_path.exists() else "missing"
    lines += [
        "## Row comparison",
        f"- Parsed: {parsed_count}",
        f"- Cleaned: {clean_count}",
        f"- Medal rejections: {rejected_count}",
        f"- Stacked: {len(pd.read_csv(stacked_path)) if stacked_path.exists() else 'missing'}",
        f"- Final: {final_count}",
        "",
    ]

    report = PROJECT_ROOT / "reports/final_data_check.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines), encoding="utf-8")
    print(report.read_text(encoding="utf-8"))
    return report


if __name__ == "__main__":
    main()
