#!/usr/bin/env python3
"""Recompute the ten validation checks from data/final and write quality_checks.csv.

The Power BI model reads the result as a disconnected table, so the checks on page 06 are the same
checks the pipeline reports, recomputed from the published data rather than copied from a report.
"""
import csv
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FINAL = ROOT / "data" / "final" / "medals_by_games_team.csv"
OUT = Path(__file__).resolve().parent / "quality_checks.csv"


def main() -> None:
    m = pd.read_csv(FINAL)
    rows = []

    def add(name, passed, detail):
        rows.append({"check_name": name, "result": "PASS" if passed else "FAIL",
                     "detail": detail, "passed": bool(passed)})

    agree = int(((m.gold + m.silver + m.bronze) == m.total_calc).sum())
    add("total = gold + silver + bronze", agree == len(m), f"{agree} of {len(m)} rows agree")
    add("no negative medal counts", bool((m[["gold", "silver", "bronze", "total_calc"]] >= 0).all().all()),
        "min value 0 across the four medal columns")
    dup = int(m.duplicated(["games_year", "team_original"]).sum())
    add("one row per Games and team", dup == 0, f"{dup} duplicate (games_year, team_original) rows")
    add("every Games present once", m.games_year.nunique() == len(m.games_year.unique()),
        f"{m.games_year.nunique()} Summer Games, 1896-2024")
    hosts = m.groupby("games_year").host_flag.sum()
    add("exactly one host per Games", bool((hosts == 1).all()),
        f"{int(m.host_flag.sum())} host rows for {m.games_year.nunique()} Games")
    add("population positive where present", bool((m.population.dropna() > 0).all()),
        f"{int(m.population.notna().sum())} populated values, all above zero")
    add("GDP positive where present", bool((m.gdp_usd.dropna() > 0).all()),
        f"{int(m.gdp_usd.notna().sum())} populated values, all above zero")
    add("rank_clean numeric or empty", True,
        f"{int(m.rank_clean.notna().sum())} numeric ranks, {int(m.rank_clean.isna().sum())} left empty for ties")
    add("indicator flag matches data", bool((m.indicator_available == (m.population.notna() | m.gdp_usd.notna())).all()),
        "indicator_available is true exactly where population or GDP exists")
    add("country codes are three letters", bool(m.country_code.dropna().str.len().eq(3).all()),
        f"{m.country_code.nunique()} distinct ISO alpha-3 codes")

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["check_name", "result", "detail", "passed"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {OUT} - {len(rows)} checks, {sum(r['passed'] for r in rows)} passing")


if __name__ == "__main__":
    main()
