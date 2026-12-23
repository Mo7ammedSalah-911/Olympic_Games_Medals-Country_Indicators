"""Trace random final rows back to their raw record and the change-log steps that touched them.

The defense asks for three random final rows traced to the raw source and to every change-log step.
This script picks them with a fixed seed so the drill is reproducible, then for each row:
  * finds the Games' cached raw page and the exact team label inside it,
  * lists the parsed row (the interim record the cleaning stage received),
  * lists every change-log rule whose step applies to that row.

Usage: python scripts/trace_rows.py [--rows 3] [--seed 7]
"""

from __future__ import annotations

import argparse
import random
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import PROJECT_ROOT, get


def _paths() -> dict[str, Path]:
    return {
        "final": PROJECT_ROOT / str(get("paths", "final")) / "medals_by_games_team.csv",
        "changelog": PROJECT_ROOT / str(get("paths", "reports")) / "cleaning_changelog.csv",
        "parsed": PROJECT_ROOT / str(get("paths", "interim")) / "medals_parsed",
        "clean": PROJECT_ROOT / str(get("paths", "interim")) / "medals_clean.csv",
        "mapping": PROJECT_ROOT / str(get("paths", "interim")) / "team_mapping.csv",
        "cache": PROJECT_ROOT / str(get("scraper", "cache_dir")),
    }


def raw_hit(games_year: int, team_raw: str, cache_dir: Path) -> str:
    """Return the raw page and a short excerpt around the team label, or say it is absent."""
    page = cache_dir / f"{games_year}_medal_table.html"
    if not page.exists():
        return f"raw page missing: {page.name}"
    html = page.read_text(encoding="utf-8", errors="ignore")
    needle = re.escape(team_raw)
    match = re.search(rf">[^<]*{needle}[^<]*<", html)
    if not match:
        return f"{page.name}: label not found verbatim"
    start = max(0, match.start() - 60)
    excerpt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html[start:match.end() + 120]))
    return f"{page.name}: ...{excerpt.strip()[:180]}..."


def trace(rows: int, seed: int) -> str:
    paths = _paths()
    final = pd.read_csv(paths["final"])
    changelog = pd.read_csv(paths["changelog"])
    clean = pd.read_csv(paths["clean"])
    mapping = pd.read_csv(paths["mapping"], dtype="string")
    rng = random.Random(seed)
    picks = sorted(rng.sample(range(len(final)), rows))

    lines = [
        "# Trace drill",
        "",
        f"Three random final rows, seed {seed}, from `data/final/medals_by_games_team.csv` "
        f"({len(final)} rows).",
        "",
    ]
    for pick in picks:
        row = final.iloc[pick]
        year, team = int(row["games_year"]), str(row["team_original"])
        lines += [f"## Row {pick}: {team} ({year})", ""]
        lines.append(
            f"- Final record: gold {row['gold']}, silver {row['silver']}, bronze {row['bronze']}, "
            f"total_calc {row['total_calc']}, country_code {row['country_code']}, "
            f"mapping_type {row['mapping_type']}"
        )
        parsed_path = paths["parsed"] / f"games_{year}.csv"
        parsed = pd.read_csv(parsed_path) if parsed_path.exists() else pd.DataFrame()
        hit = parsed.loc[parsed["team_text_clean"].astype("string").eq(team)]
        if len(hit):
            record = hit.iloc[0]
            lines.append(
                f"- Raw parsed record in `data/interim/medals_parsed/games_{year}.csv`: "
                f"`team_raw` {record['team_raw']!r}, `noc_code` {record['noc_code']}, "
                f"`rank_raw` {record['rank_raw']!r}, medals {record['gold']}/{record['silver']}/"
                f"{record['bronze']}, `host_flag` {record['host_flag']}, "
                f"layout {record['source_layout']}"
            )
            lines.append(f"- Raw page: {raw_hit(year, str(record['team_raw']), paths['cache'])}")
        else:
            lines.append(f"- Parsed record not found in `games_{year}.csv`")
        mapped = mapping.loc[mapping["team_original"].astype("string").eq(team)]
        if len(mapped):
            entry = mapped.iloc[0]
            lines.append(
                f"- Mapping decision in `data/interim/team_mapping.csv`: "
                f"{entry['noc_code']} -> {entry['country_code']} ({entry['mapping_type']}) - "
                f"{entry['note']}"
            )
        clean_hit = clean.loc[
            clean["games_year"].eq(year) & clean["team_original"].astype("string").eq(team)
        ]
        if len(clean_hit):
            lines.append(
                f"- Cleaned record: `team_clean` {clean_hit.iloc[0]['team_clean']!r}, "
                f"`rank_clean` {clean_hit.iloc[0]['rank_clean']}"
            )
        steps = changelog.loc[
            changelog["step"].astype("string").str.contains("medals", na=False)
            | changelog["step"].astype("string").eq("Team mapping")
        ]
        lines.append("- Change-log steps that apply to this row:")
        for entry in steps.itertuples(index=False):
            lines.append(
                f"  - `{entry.rule}` on `{entry.column}`: {entry.rows_affected} rows, "
                f"example {entry.before_example!r} -> {entry.after_example!r}"
            )
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Trace random final rows to raw data")
    parser.add_argument("--rows", type=int, default=3)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    report = trace(args.rows, args.seed)
    output = PROJECT_ROOT / str(get("paths", "reports")) / "trace_drill.md"
    output.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nWritten to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
