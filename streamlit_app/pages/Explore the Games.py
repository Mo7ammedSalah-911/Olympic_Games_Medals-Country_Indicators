"""Explore the Games: animated bar race, one-Games rankings and the host effect."""

from __future__ import annotations

import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

import data as datalib  # noqa: E402
from components import charts  # noqa: E402
from components import filters as filter_bar  # noqa: E402
from components import topnav  # noqa: E402
from components.layout import inject_css, empty_state, finding, note, page_header, section  # noqa: E402

inject_css()
topnav.render()

medals = datalib.load_medals()
filters = filter_bar.sidebar(medals)
frame = filter_bar.apply(medals, filters)
measure = filters["measure"]
measure_label = filters["measure_label"]

page_header(
    "Explore the Games",
    "Watch the table change, then look at one Games",
    "A bar race across every Games in view, the full ranking for one edition, and how hosts do "
    "when they host compared with the Games either side.",
)

if frame.empty:
    empty_state("No rows match these filters. Widen the year range or clear a filter in the sidebar.")
    st.stop()

countries = datalib.country_games(frame)
if countries.empty:
    empty_state("No country has a medal in this selection, so there is nothing to explore.")
    st.stop()

section("Bar race")

st.plotly_chart(
    charts.bar_race(countries, measure, measure_label),
    width="stretch",
    config={"displayModeBar": False, "responsive": True},
    key="explore_race",
)

years = sorted(int(year) for year in countries["games_year"].unique())
top_n = 12
appearances = set()
for year in years:
    appearances.update(countries.loc[countries["games_year"] == year].nlargest(top_n, measure)["name_common"])
last = countries.loc[countries["games_year"] == years[-1]].nlargest(1, measure)
leader = last.iloc[0] if not last.empty else None
finding(
    f"{len(appearances)} different countries reach the top {top_n} at some point between {years[0]} and "
    f"{years[-1]}"
    + (f"; at the {years[-1]} Games {leader['name_common']} leads with {int(leader[measure])}." if leader is not None else ".")
)
note(
    "Press Play to run the race and Pause to stop it. Nothing moves until you press Play, so the page "
    "stays still for readers who prefer reduced motion."
)

section("Ranking for one Games")

year = st.selectbox("Games year", options=years, index=len(years) - 1, key="explore_year")
one_games = countries.loc[countries["games_year"] == year].copy()
one_games = datalib.add_rates(one_games, measure)
one_games = one_games.sort_values([measure, "country_code"], ascending=[False, True]).reset_index(drop=True)
one_games["rank"] = np.arange(1, len(one_games) + 1)

table = pd.DataFrame(
    {
        "rank": one_games["rank"],
        "country": one_games["name_common"],
        "code": one_games["country_code"],
        "gold": one_games["gold"],
        "silver": one_games["silver"],
        "bronze": one_games["bronze"],
        "total medals": one_games["total_calc"],
        "medals per million": one_games["per_million"],
        "teams mapped to this country": one_games["teams"],
    }
)
if measure not in ("total_calc", "gold", "silver", "bronze"):
    table[f"{measure_label.lower()} (selected measure)"] = one_games[measure]
st.dataframe(
    table,
    width="stretch",
    hide_index=True,
    height=420,
    column_config={
        "medals per million": st.column_config.NumberColumn(format="%.2f"),
        "total medals": st.column_config.NumberColumn(format="%d"),
    },
)

winner = one_games.iloc[0]
host_rows = one_games.loc[one_games["host_flag"]]
host_text = (
    f" The host, {host_rows.iloc[0]['name_common']}, finished {int(host_rows.iloc[0]['rank'])}."
    if not host_rows.empty
    else " No host country row has medals at this Games."
)
finding(
    f"At the {year} Games, {int(len(one_games))} countries won medals and {winner['name_common']} leads "
    f"with {int(winner[measure])}.{host_text}"
)

note(
    "The last column shows which team labels were summed into a country, so East and West Germany appear "
    "as one German row with both team names."
)

section("Host effect")

hosts = datalib.host_effect(frame, measure)
if hosts.empty:
    empty_state("No host country has medals in this selection, so there is no host effect to show.")
else:
    st.plotly_chart(
        charts.host_share_chart(hosts),
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
        key="explore_hosts",
    )
    own = hosts["share"].mean() * 100
    before = hosts["share_before"].mean() * 100
    after = hosts["share_after"].mean() * 100
    finding(
        f"Hosts average {own:.1f}% of all medals at their own Games, against {before:.1f}% in the Games "
        f"before and {after:.1f}% in the Games after."
    )
    st.dataframe(
        hosts.assign(
            share=hosts["share"] * 100,
            share_before=hosts["share_before"] * 100,
            share_after=hosts["share_after"] * 100,
        ).rename(
            columns={
                "games_year": "hosted Games",
                "country_code": "code",
                "name_common": "host",
                "medals": f"{measure_label} won",
                "share": "share at own Games (%)",
                "share_before": "share before (%)",
                "share_after": "share after (%)",
            }
        ),
        width="stretch",
        hide_index=True,
        column_config={
            "share at own Games (%)": st.column_config.NumberColumn(format="%.1f"),
            "share before (%)": st.column_config.NumberColumn(format="%.1f"),
            "share after (%)": st.column_config.NumberColumn(format="%.1f"),
        },
    )
    note(
        "Share is the host's medals divided by all medals at that Games. A blank cell means the host won "
        "no medals in that neighbouring Games or did not enter it."
    )
