"""Generate visualization notes from real saved data without inventing blocked results."""

import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import PROJECT_ROOT, get


def main() -> Path:
    """Write one two-sentence section for each required figure."""
    parsed_files = sorted((PROJECT_ROOT / "data/interim/medals_parsed").glob("games_*.csv"))
    clean_files = sorted((PROJECT_ROOT / "data/interim/medals_clean").glob("games_*.csv"))
    before = after = 0.0
    if parsed_files and clean_files:
        parsed = pd.concat([pd.read_csv(path) for path in parsed_files], ignore_index=True)
        cleaned = pd.concat([pd.read_csv(path) for path in clean_files], ignore_index=True)
        columns = [column for column in ["rank_raw", "gold", "silver", "bronze", "total_raw", "host_flag"]
                   if column in parsed and column in cleaned]
        before = float(pd.concat([parsed[column].isna() for column in columns], axis=1).mean().mean() * 100)
        after = float(pd.concat([cleaned[column].isna() for column in columns], axis=1).mean().mean() * 100)

    raw_path = PROJECT_ROOT / "data/interim/wb_population_raw.csv"
    clean_path = PROJECT_ROOT / "data/interim/wb_population_clean_wide.csv"
    before_rows = after_rows = 0
    year = int(get("figure_games_year"))
    if raw_path.exists() and clean_path.exists():
        raw = pd.read_csv(raw_path)
        clean = pd.read_csv(clean_path)
        before_rows = int(raw[str(year)].notna().sum()) if str(year) in raw else 0
        after_rows = int(clean[str(year)].notna().sum()) if str(year) in clean else 0

    lines = [
        "# Visualization Notes",
        "",
        "## Figure 1: Egypt medals across Games",
        "Pending the integrated Egypt case-study dataset; 1960 RAU is not included because it remains `no_current_country`.",
        "Decide whether the United Arab Republic should be assigned to Egypt before interpreting that historical gap.",
        "",
        "## Figure 2: Medals against GDP",
        "Pending the integrated final table and real country metadata for the configured Games year.",
        "The log-log scatter excludes missing, zero, negative and non-finite values and will report the excluded count when real inputs exist.",
        "",
        "## Figure 3: Top 15 medals per million people",
        "Pending `efficiency_ranking.csv` from the real integrated medal data.",
        "Countries will be sorted by medals per million for the configured Games year after teams sharing a country code are summed.",
        "",
        "## Figure 4: Missing values before and after cleaning",
        f"Mean missingness across shared medal columns changed from {before:.2f}% to {after:.2f}% after cleaning.",
        "The horizontal bars compare the same source columns before and after the cleaning stage.",
        "",
        "## Figure 5: Population before and after aggregate removal",
        f"For {year}, the raw population series has {before_rows} populated rows and the cleaned series has {after_rows}.",
        "This box plot shows the population distribution before and after World Bank regional aggregates are removed.",
        "",
        "## Figure 6: Main merge outcomes",
        "Pending a real REST Countries `countries_api.csv` and the resulting `merge_log.json`.",
        "The chart will compare matched, left-only and right-only rows from the medals-to-countries merge.",
        "",
    ]
    path = PROJECT_ROOT / "reports/visualization_notes.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


if __name__ == "__main__":
    print(main())
