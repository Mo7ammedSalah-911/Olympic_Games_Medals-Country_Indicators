"""Generate code-grounded answers for the six official Project 7 defense questions."""

from pathlib import Path
import json
import re
import sys
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import PROJECT_ROOT, get
from src.validate import check_total_raw


def total_raw_result() -> tuple[int, pd.DataFrame]:
    """Run the real Check 1 and keep the failing rows for the defense answer."""
    path = PROJECT_ROOT / "data/interim/medals_stacked.csv"
    if not path.exists():
        return 0, pd.DataFrame()
    failures = check_total_raw({"medals": pd.read_csv(path)})
    return len(failures), failures


def layout_counts() -> dict[str, int]:
    """Count detected source layouts from parsed medal output."""
    path = PROJECT_ROOT / "data/interim/medals_parsed"
    counts = {}
    for file in sorted(path.glob("games_*.csv")):
        frame = pd.read_csv(file)
        if "source_layout" in frame:
            for layout, count in frame["source_layout"].value_counts().items():
                counts[str(layout)] = counts.get(str(layout), 0) + int(count)
    return counts


def locate(module: str, function: str) -> str:
    """Return the real line span of a function so the answers cannot drift from the code."""
    path = PROJECT_ROOT / module
    if not path.exists():
        return "not found"
    lines = path.read_text(encoding="utf-8").splitlines()
    start = None
    for index, line in enumerate(lines, start=1):
        if line.startswith(f"def {function}("):
            start = index
            break
    if start is None:
        return "not found"
    end = len(lines)
    for index in range(start, len(lines)):
        line = lines[index]
        if line and not line[0].isspace() and not line.startswith(")"):
            end = index
            break
    return f"{start}-{end}"


def fix_line_references(text: str) -> str:
    """Rewrite every '`file`: `function` at lines X-Y' claim with the measured span."""
    pattern = re.compile(r"`([\w./]+\.py)`: `(\w+)` at (?:lines )?[0-9-]+\.")
    return pattern.sub(lambda m: f"`{m.group(1)}`: `{m.group(2)}` at lines {locate(m.group(1), m.group(2))}.", text)


def main() -> Path:
    """Write real-data findings and exact code locations for oral defense."""
    stacked = PROJECT_ROOT / "data/interim/medals_stacked.csv"
    mapping_path = PROJECT_ROOT / "data/interim/team_mapping.csv"
    indicators = PROJECT_ROOT / "data/interim/indicators_long.csv"
    rejection = PROJECT_ROOT / "data/rejected/validation_total_raw.csv"

    failures, failed_rows = total_raw_result()
    mapping = pd.read_csv(mapping_path) if mapping_path.exists() else pd.DataFrame()
    stacked_frame = pd.read_csv(stacked) if stacked.exists() else pd.DataFrame()
    indicator_frame = pd.read_csv(indicators) if indicators.exists() else pd.DataFrame()
    layouts = layout_counts()

    without_country = mapping.loc[
        mapping["mapping_type"].eq("no_current_country")
        if "mapping_type" in mapping else []
    ] if len(mapping) else pd.DataFrame()
    pre1960 = int(
        stacked_frame.loc[pd.to_numeric(stacked_frame["games_year"], errors="coerce").lt(
            int(get("indicators", "first_year"))
        )].shape[0]
    ) if "games_year" in stacked_frame else 0

    lines = [
        "# Defense Answers",
        "",
        "## Q1: Soviet Union and historical team mapping",
        "",
        "### Short answer",
        "We keep every Olympic name in `team_original` and map only a unique, reviewable successor. URS, EUN, ROC, TCH, YUG and other teams with no clear single successor remain `no_current_country`; GDR, FRG and EUA are successors of Germany and map to DEU.",
        "",
        "### Why",
        "Historical teams can cross modern borders or combine several countries. Guessing a successor would make the medal ranking politically and statistically misleading.",
        "",
        "### Show in code",
        "- `src/team_mapping.py`: `build_team_mapping` at lines 57-105.",
        "- `src/team_mapping.py`: `team_mapping_stage` at lines 148-159.",
        "- `src/team_mapping.py`: `write_fuzzy_review` at lines 161-188.",
        "- `config.yaml`: `cleaning.manual_team_mappings` and `cleaning.no_current_country_nocs`.",
        "",
        "### What we found",
        f"{len(mapping)} team mapping rows exist. "
        f"{len(without_country)} are explicitly `no_current_country`. "
        f"These teams are written to `reports/teams_without_country.csv` when integration runs; they are excluded from the efficiency ranking and counted before exclusion.",
        "",
        "### Live demo",
        "`python -m src.pipeline --stage clean`",
        "Then open `data/interim/team_mapping.csv`, `data/interim/fuzzy_review.csv` and `config.yaml`.",
        "",
        "**Follow-up variations:** change `thresholds.fuzzy_threshold` and rerun clean; change only an explicit mapping in `config.yaml`; never accept a fuzzy guess as an automatic mapping.",
        "",
        "## Q2: Different Wikipedia table layouts",
        "",
        "### Short answer",
        "`detect_layout()` classifies by named headers, and `_header_and_columns()` maps names to logical columns. Type 1 has Team/NOC and rank, type 2 uses Nation and rank, and type 3 has no rank.",
        "",
        "### Why",
        "Wikipedia layouts changed over time, so fixed column positions are unsafe.",
        "",
        "### Show in code",
        "- `src/scrape_medals.py`: `_header_and_columns` at lines 410-447.",
        "- `src/scrape_medals.py`: `detect_layout` at lines 449-463.",
        "- `src/scrape_medals.py`: `extract_layout_type1` at 584-587.",
        "- `src/scrape_medals.py`: `extract_layout_type2` at 589-592.",
        "- `src/scrape_medals.py`: `extract_layout_type3` at 594-598.",
        "",
        "### What we found",
        f"Parsed-layout row counts: {layouts or 'layout data unavailable until parsed rows are reloaded'}. "
        "All extractors return `PARSED_COLUMNS`, and the scraper tests prove that contract.",
        "",
        "### Live demo",
        "`python -m pytest tests/test_scraper.py -q`",
        "`python -m src.pipeline --stage scrape`",
        "",
        "**Follow-up variations:** add a fixture for a new table and change layout detection; rerun only scrape.",
        "",
        "## Q3: Population and held-year alignment",
        "",
        "### Short answer",
        "Indicators must use the held year, not the Games label. Tokyo 2020 uses 2021. Games before 1960 have no World Bank population or GDP and are marked unavailable.",
        "",
        "### Why",
        "Using 2024 population for 1900 or 2020 population for Tokyo would compare medal counts with the wrong economic era.",
        "",
        "### Show in code",
        "- `src/transform.py`: `assign_years` at lines 101-164.",
        "- `src/transform.py`: `wide_to_long` at lines 47-78.",
        "- `src/transform.py`: `stack_medals` at lines 167-203.",
        "",
        "### What we found",
        f"{pre1960} stacked medal rows belong to pre-1960 Games and are unavailable. "
        f"The stacked table contains {len(stacked_frame)} rows; Tokyo held year is stored in `held_year`.",
        "",
        "### Live demo",
        "`python -m pytest tests/test_transform.py -q`",
        "`python -m src.pipeline --stage transform`",
        "",
        "## Q4: Total raw equals gold plus silver plus bronze",
        "",
        "### Short answer",
        "`total_raw` is the scraped text and `total_calc` is the integer sum. Check 1 compares them on the stacked medal table.",
        "",
        "### Why",
        "Wikipedia footnotes or totals rows can differ from simple medal-cell sums, so validation exposes those discrepancies.",
        "",
        "### Show in code",
        "- `src/validate.py`: `check_total_raw` at lines 48-62.",
        "- `src/validate.py`: `run_all` writes `data/rejected/validation_<name>.csv`.",
        "",
        "### What we found",
        f"The real stacked table has {failures} failing rows.",
        f"Falling rows are saved to `{rejection.as_posix()}` when validation runs.",
        "",
        "### Live demo",
        "`python -m src.pipeline --stage validate`",
        "`python -m pytest tests/test_validate.py -q`",
        "",
        "## Q5: Why REST Countries requests only selected fields",
        "",
        "### Short answer",
        "The API can require `fields`, and the project requests only name, cca2, cca3, cioc, region and subregion. This is smaller, faster and less coupled to unrelated schema.",
        "",
        "### Why",
        "It reduces memory and response size and prevents unused fields from becoming an accidental dependency.",
        "",
        "### Show in code",
        "- `src/fetch_restcountries.py`: `countries_url` at lines 27-32.",
        "- `src/fetch_restcountries.py`: `flatten_countries` at lines 48-67.",
        "- `src/http_utils.py`: `get_json` at lines 35-98.",
        "- `config.yaml`: `api.fields`, `api.timeout`, `api.retries`, `api.backoff_factor`.",
        "",
        "### What we found",
        "The saved REST Countries raw file currently contains a 313-byte deprecation JSON object, not a country list. The exact network command is `python -m src.pipeline --download --stage ingest`.",
        "",
        "### Live demo",
        "`python -m pytest tests/test_fetch_restcountries.py tests/test_http_utils.py -q`",
        "`python -m src.pipeline --download --stage ingest`",
        "",
        "## Q6: Why medals versus GDP uses log scales",
        "",
        "### Short answer",
        "GDP and medal totals span very different magnitudes. Log scales keep the many small and middle countries visible instead of compressing them beside the largest economies.",
        "",
        "### Why",
        "The chart uses positive GDP and medal values only. Zero or missing values are excluded and counted in the visualization notes.",
        "",
        "### Show in code",
        "- `src/plot_utils.py`: `save_scatter_plot` at lines 96-139.",
        "- `src/figures.py`: `_make_gdp_figure`.",
        "- `src/figures.py`: `make_all_figures` at lines 197-222.",
        "",
        "### What we found",
        "The live GDP scatter is pending the missing REST Countries integration gate. The plot helper is already tested to drop zero and missing log-incompatible values.",
        "",
        "### Live demo",
        "`python -m pytest tests/test_figures.py -q`",
        "`python -m src.pipeline --stage figures`",
        "",
    ]
    report = PROJECT_ROOT / "reports/defense_answers.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(fix_line_references("\n".join(lines)), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(main())
