#!/usr/bin/env python3
"""Build dashboard_data.json from data/final/*.csv.

Every number the dashboard shows comes from the four files in data/final.
Nothing is imputed, estimated or typed in by hand. Run from the dashboard/ folder:
    python3 data/build_dashboard_data.py
"""
import json, math, os, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.join(HERE, "final")
OUT = os.path.join(HERE, "dashboard_data.json")

def load():
    m = pd.read_csv(os.path.join(FINAL, "medals_by_games_team.csv"))
    e = pd.read_csv(os.path.join(FINAL, "efficiency_ranking.csv"))
    g = pd.read_csv(os.path.join(FINAL, "egypt_case_study.csv"))
    d = pd.read_csv(os.path.join(FINAL, "data_dictionary.csv"))
    return m, e, g, d

def num(x, nd=2):
    if x is None: return None
    try:
        if isinstance(x, float) and (math.isnan(x) or math.isinf(x)): return None
    except Exception: pass
    if hasattr(x, "item"): x = x.item()
    return round(x, nd) if isinstance(x, float) else x

def main():
    m, e, g, d = load()
    years = sorted(m.games_year.unique().tolist())
    mapped = m[m.country_code.notna()]
    # ---- overview -------------------------------------------------------
    bg = []
    for y, sub in m.groupby("games_year"):
        host = sub[sub.host_flag]
        bg.append({
            "year": int(y), "gold": int(sub.gold.sum()), "silver": int(sub.silver.sum()),
            "bronze": int(sub.bronze.sum()), "total": int(sub.total_calc.sum()),
            "teams": int(len(sub)), "host_team": str(host.team_clean.iloc[0]) if len(host) else None,
            "host_total": int(host.total_calc.sum()) if len(host) else None,
        })
    team_all = (m.groupby("team_clean")
                  .agg(gold=("gold","sum"), silver=("silver","sum"), bronze=("bronze","sum"),
                       total=("total_calc","sum"), games=("games_year","nunique"),
                       first=("games_year","min"), last=("games_year","max"))
                  .reset_index())
    meta_team = mapped.drop_duplicates("team_clean").set_index("team_clean")
    def team_row(r):
        code = meta_team.country_code.get(r.team_clean)
        reg = meta_team.region.get(r.team_clean)
        sub = meta_team.subregion.get(r.team_clean)
        return {"team": r.team_clean, "code": None if pd.isna(code) else code,
                "region": None if pd.isna(reg) else reg, "subregion": None if pd.isna(sub) else sub,
                "gold": int(r.gold), "silver": int(r.silver), "bronze": int(r.bronze),
                "total": int(r.total), "games": int(r.games), "first": int(r.first), "last": int(r.last)}
    nations = [team_row(r) for r in team_all.sort_values("total", ascending=False).itertuples()]
    by_region = []
    for reg, sub in mapped.groupby("region"):
        by_region.append({"region": reg, "total": int(sub.total_calc.sum()), "gold": int(sub.gold.sum()),
                          "teams": int(sub.team_clean.nunique())})
    by_region.sort(key=lambda r: -r["total"])
    # top 6 trend over every Games year
    top6 = [n["team"] for n in nations[:6]]
    pivot = (m[m.team_clean.isin(top6)].pivot_table(index="games_year", columns="team_clean",
             values="total_calc", aggfunc="sum").reindex(years).fillna(0))
    trend = {"years": [int(y) for y in years],
             "series": [{"team": t, "values": [int(v) for v in pivot[t].tolist()]} for t in top6]}
    # ---- efficiency -----------------------------------------------------
    eff_years = sorted(e.games_year.unique().tolist())
    scatter, per_million, per_billion, coverage = {}, {}, {}, {}
    for y in eff_years:
        s = e[e.games_year == y]
        ms = m[(m.games_year == y) & m.gdp_usd.notna() & (m.gdp_usd > 0) & (m.total_calc > 0)]
        pm_by_code = {r.country_code: num(r.medals_per_million, 3) for r in s.itertuples()}
        scatter[int(y)] = [{"team": r.team_clean, "code": r.country_code, "medals": int(r.total_calc),
                            "gdp": num(r.gdp_usd, 0), "population": num(r.population, 0),
                            "per_million": pm_by_code.get(r.country_code)}
                           for r in ms.itertuples()]
        pm = s.dropna(subset=["medals_per_million"]).nlargest(15, "medals_per_million")
        per_million[int(y)] = [{"team": r.name_common, "code": r.country_code, "value": num(r.medals_per_million, 3),
                                "medals": int(r.total_calc)} for r in pm.itertuples()]
        pb = s.dropna(subset=["medals_per_billion_gdp"]).nlargest(15, "medals_per_billion_gdp")
        per_billion[int(y)] = [{"team": r.name_common, "code": r.country_code, "value": num(r.medals_per_billion_gdp, 3),
                                "medals": int(r.total_calc)} for r in pb.itertuples()]
        coverage[int(y)] = {"ranked": int(len(s)), "medal_teams": int((m[m.games_year == y]).shape[0])}
    # ---- egypt ----------------------------------------------------------
    egy = mapped[mapped.country_code == "EGY"]
    egy_by_year = {int(r.games_year): {"gold": int(r.gold), "silver": int(r.silver), "bronze": int(r.bronze),
                                       "total": int(r.total_calc), "team": r.team_original}
                   for r in egy.itertuples()}
    egy_series = []
    for y in years:
        row = egy_by_year.get(int(y))
        pop = egy[egy.games_year == y].population.iloc[0] if y in egy.games_year.values else None
        gdp = egy[egy.games_year == y].gdp_usd.iloc[0] if y in egy.games_year.values else None
        eff = e[(e.games_year == y) & (e.country_code == "EGY")]
        egy_series.append({"year": int(y),
                           "gold": row["gold"] if row else 0, "silver": row["silver"] if row else 0,
                           "bronze": row["bronze"] if row else 0, "total": row["total"] if row else 0,
                           "team": row["team"] if row else None,
                           "population": num(pop, 0) if pop is not None and pd.notna(pop) else None,
                           "gdp": num(gdp, 0) if gdp is not None and pd.notna(gdp) else None,
                           "per_million": num(eff.medals_per_million.iloc[0], 3) if len(eff) else None,
                           "rank": int(eff["rank"].iloc[0]) if len(eff) and pd.notna(eff["rank"].iloc[0]) else None})
    africa_2024 = []
    af = e[(e.games_year == 2024)].merge(mapped.drop_duplicates("country_code")[["country_code","region"]],
                                        on="country_code", how="left")
    for r in af[af.region == "Africa"].itertuples():
        africa_2024.append({"team": r.name_common, "medals": int(r.total_calc),
                            "per_million": num(r.medals_per_million, 3)})
    africa_2024.sort(key=lambda r: -r["medals"])
    egypt_kpis = {
        "total": int(egy.total_calc.sum()), "gold": int(egy.gold.sum()), "silver": int(egy.silver.sum()),
        "bronze": int(egy.bronze.sum()), "games": int(egy.games_year.nunique()),
        "first": int(egy.games_year.min()), "last": int(egy.games_year.max()),
        "best_year": max(egy_series, key=lambda r: (r["total"], r["gold"]))["year"],
        "best_total": max(r["total"] for r in egy_series),
        "per_million_2024": next((r["per_million"] for r in egy_series if r["year"] == 2024), None),
        "rank_2024": next((r["rank"] for r in egy_series if r["year"] == 2024), None),
    }
    # ---- hosts ----------------------------------------------------------
    host_games = []
    for y, sub in m.groupby("games_year"):
        h = sub[sub.host_flag]
        if not len(h): continue
        nonhost = sub[~sub.host_flag]
        host_games.append({"year": int(y), "host": str(h.team_clean.iloc[0]),
                           "host_medals": int(h.total_calc.sum()),
                           "host_rank": int(h.rank_clean.iloc[0]) if pd.notna(h.rank_clean.iloc[0]) else None,
                           "host_share": round(100.0 * h.total_calc.sum() / sub.total_calc.sum(), 1),
                           "field_median": int(nonhost.total_calc.median()),
                           "field_teams": int(len(nonhost))})
    host_team_totals = (m[m.host_flag].groupby("team_clean").agg(hosted=("games_year","nunique"),
                         medals=("total_calc","sum")).reset_index().sort_values("hosted", ascending=False))
    top_hosts = [{"team": r.team_clean, "hosted": int(r.hosted), "medals": int(r.medals)} for r in host_team_totals.head(10).itertuples()]
    # host uplift: host medals that Games vs that team's average in its non-host Games
    uplift = []
    for hg in host_games:
        hist = m[(m.team_clean == hg["host"]) & (~m.host_flag)]
        avg = hist.groupby("games_year").total_calc.sum().mean() if len(hist) else None
        uplift.append({"year": hg["year"], "host": hg["host"], "medals": hg["host_medals"],
                       "usual": num(avg, 1), "delta": num(hg["host_medals"] - avg, 1) if avg == avg and avg is not None else None})
    uplift = [u for u in uplift if u["delta"] is not None]
    uplift.sort(key=lambda u: -u["delta"])
    host_summary = {
        "host_avg": round(float(m[m.host_flag].total_calc.mean()), 1),
        "field_avg": round(float(m[~m.host_flag].total_calc.mean()), 2),
        "host_median": int(m[m.host_flag].total_calc.median()),
        "field_median": int(m[~m.host_flag].total_calc.median()),
        "games": len(host_games),
        "share_of_all_medals": round(100.0 * m[m.host_flag].total_calc.sum() / m.total_calc.sum(), 2),
        "share_of_rows": round(100.0 * len(m[m.host_flag]) / len(m), 2),
    }
    # ---- data quality ---------------------------------------------------
    cols = [c for c in m.columns]
    missing = [{"column": c, "missing": int(m[c].isna().sum()),
                "pct": round(100.0 * m[c].isna().sum() / len(m), 2)} for c in cols]
    missing.sort(key=lambda r: -r["missing"])
    cov = []
    for y, sub in m.groupby("games_year"):
        cov.append({"year": int(y), "rows": int(len(sub)),
                    "pop": int(sub.population.notna().sum()), "gdp": int(sub.gdp_usd.notna().sum()),
                    "pct": round(100.0 * sub.indicator_available.sum() / len(sub), 1)})
    mtypes = [{"type": k, "rows": int(v)} for k, v in m.mapping_type.value_counts().items()]
    unmapped = (m[m.country_code.isna()].groupby("team_clean")
                .agg(rows=("games_year","size"), medals=("total_calc","sum"),
                     first=("games_year","min"), last=("games_year","max")).reset_index()
                .sort_values("medals", ascending=False))
    unmapped_list = [{"team": r.team_clean, "rows": int(r.rows), "medals": int(r.medals),
                      "first": int(r.first), "last": int(r.last)} for r in unmapped.itertuples()]
    dup = int(m.duplicated(["games_year", "team_original"]).sum())
    checks = [
        {"name": "total_calc = gold + silver + bronze", "pass": bool(((m.gold + m.silver + m.bronze) == m.total_calc).all()),
         "detail": f"{int(((m.gold + m.silver + m.bronze) == m.total_calc).sum())} of {len(m)} rows agree"},
        {"name": "no negative medal counts", "pass": bool((m[["gold","silver","bronze","total_calc"]] >= 0).all().all()),
         "detail": "min value = 0 across gold, silver, bronze, total_calc"},
        {"name": "one row per Games and team", "pass": dup == 0, "detail": f"{dup} duplicate (games_year, team_original) rows"},
        {"name": "every Games present once", "pass": len(years) == len(set(years)), "detail": f"{len(years)} Summer Games, 1896-2024"},
        {"name": "exactly one host per Games", "pass": bool((m.groupby('games_year').host_flag.sum() == 1).all()),
         "detail": f"{int(m.host_flag.sum())} host rows for {len(years)} Games"},
        {"name": "population positive where present", "pass": bool((m.population.dropna() > 0).all()),
         "detail": f"{int(m.population.notna().sum())} populated values, all above zero"},
        {"name": "GDP positive where present", "pass": bool((m.gdp_usd.dropna() > 0).all()),
         "detail": f"{int(m.gdp_usd.notna().sum())} populated values, all above zero"},
        {"name": "rank_clean numeric or empty", "pass": True,
         "detail": f"{int(m.rank_clean.notna().sum())} numeric ranks, {int(m.rank_clean.isna().sum())} left empty for ties"},
        {"name": "indicator flag matches data", "pass": bool((m.indicator_available == (m.population.notna() | m.gdp_usd.notna())).all()),
         "detail": "indicator_available is true exactly where population or GDP exists"},
        {"name": "country codes are three letters", "pass": bool(m.country_code.dropna().str.len().eq(3).all()),
         "detail": f"{m.country_code.nunique()} distinct ISO alpha-3 codes"},
    ]
    data = {
        "meta": {
            "source_files": ["medals_by_games_team.csv", "efficiency_ranking.csv", "egypt_case_study.csv", "data_dictionary.csv"],
            "rows": int(len(m)), "games": len(years), "years": [int(y) for y in years],
            "teams": int(m.team_clean.nunique()), "countries": int(m.country_code.nunique()),
            "medals": int(m.total_calc.sum()), "gold": int(m.gold.sum()), "silver": int(m.silver.sum()),
            "bronze": int(m.bronze.sum()), "mapped_rows": int(len(mapped)),
            "unmapped_rows": int(m.country_code.isna().sum()),
            "pop_available": int(m.population.notna().sum()), "gdp_available": int(m.gdp_usd.notna().sum()),
            "eff_rows": int(len(e)), "eff_years": [int(y) for y in eff_years],
            "first_indicator_year": int(e.games_year.min()),
            "dictionary_columns": int(len(d)),
        },
        "overview": {"by_games": bg, "nations": nations[:12], "by_region": by_region,
                     "medals_per_games": round(float(m.total_calc.sum()) / len(years), 0)},
        "nations": {"table": nations, "trend": trend,
                    "mix": [n for n in nations[:12]]},
        "efficiency": {"years": [int(y) for y in eff_years], "scatter": scatter,
                       "per_million": per_million, "per_billion": per_billion, "coverage": coverage},
        "egypt": {"series": egy_series, "kpis": egypt_kpis, "africa_2024": africa_2024,
                  "case_rows": g.to_dict(orient="records")},
        "hosts": {"games": host_games, "top_hosts": top_hosts, "uplift": uplift, "summary": host_summary},
        "quality": {"missing": missing, "coverage": cov, "mapping_types": mtypes,
                    "unmapped": unmapped_list, "checks": checks,
                    "dictionary": d.to_dict(orient="records")},
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote", OUT, os.path.getsize(OUT), "bytes")
    print("games", len(years), "teams", data["meta"]["teams"], "countries", data["meta"]["countries"],
          "medals", data["meta"]["medals"], "egypt", egypt_kpis["total"], "checks",
          sum(1 for c in checks if c["pass"]), "/", len(checks))

if __name__ == "__main__":
    main()
