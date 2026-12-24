"""Overview: headline numbers, medals over time, top countries and the world map."""

from __future__ import annotations

import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import streamlit as st  # noqa: E402

import data as datalib  # noqa: E402
from components import charts  # noqa: E402
from components import filters as filter_bar  # noqa: E402
from components.cards import kpi_cards  # noqa: E402
from components import topnav  # noqa: E402
from components.layout import (  # noqa: E402
    empty_state,
    finding,
    inject_css,
    note,
    page_header,
)

inject_css()
topnav.render()

medals = datalib.load_medals()
filters = filter_bar.sidebar(medals)
frame = filter_bar.apply(medals, filters)
measure = filters["measure"]
measure_label = filters["measure_label"]

page_header(
    "Overview",
    "The Olympic medal table at a glance",
    "Every Summer Games from 1896 to 2024, joined to country codes, population and GDP. "
    "Use the sidebar to narrow the years, regions or countries.",
    hero=True,
)

if frame.empty:
    empty_state("No rows match these filters. Widen the year range or clear a filter in the sidebar.")
    st.stop()

totals = datalib.games_totals(frame)
countries = datalib.country_games(frame)
team_rows_without_country = int((~frame["has_country"]).sum())

games_count = int(totals["games_year"].nunique())
country_count = int(countries["country_code"].nunique())
medal_total = int(frame[measure].sum())
gold_total = int(frame["gold"].sum())

kpi_cards(
    [
        {
            "label": "Games",
            "value": games_count,
            "note": f"{int(totals['games_year'].min())} to {int(totals['games_year'].max())}",
        },
        {
            "label": "Countries",
            "value": country_count,
            "note": f"{team_rows_without_country:,} team rows without a current country",
        },
        {
            "label": measure_label,
            "value": medal_total,
            "note": "sum of team rows in view",
        },
        {
            "label": "Gold medals",
            "value": gold_total,
            "tone": "gold",
            "note": "always gold, whatever the medal type filter",
        },
    ]
)

st.plotly_chart(
    charts.medals_over_time(totals, measure, measure_label, animate=True),
    width="stretch",
    config={"displayModeBar": False, "responsive": True},
    key="overview_time",
)

peak = totals.loc[totals[measure].idxmax()]
finding(
    f"{measure_label} peaked at the {int(peak['games_year'])} Games with {int(peak[measure]):,} "
    f"across {games_count} Games in view, {medal_total:,} in total."
)

note(
    "2020 was held in 2021; the x axis keeps the Games year the source tables use. "
    "Hover a point to see the year the Games were actually held."
)

left, right = st.columns([0.45, 0.55], gap="medium")

with left:
    st.plotly_chart(
        charts.top_countries_bar(countries, measure, measure_label),
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
        key="overview_top",
    )
    # one row per country and Games year: total the years before naming a leader
    by_country = countries.groupby("name_common", as_index=False)[measure].sum()
    leader = by_country.nlargest(1, measure).iloc[0]
    leader_total = float(by_country[measure].sum())
    share = float(leader[measure]) / leader_total * 100 if leader_total else 0
    finding(
        f"{leader['name_common']} leads with {int(leader[measure]):,} {measure_label.lower()}, "
        f"{share:.1f}% of all medals won by countries with a code in view."
    )

with right:
    by_country = (
        countries.groupby(["country_code", "name_common"], as_index=False)[measure]
        .sum()
        .sort_values(measure, ascending=False)
    )
    st.plotly_chart(
        charts.world_map(by_country, measure, measure_label),
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
        key="overview_map",
    )
    if team_rows_without_country:
        finding(
            f"{len(by_country)} countries can be placed on the map; the other "
            f"{team_rows_without_country:,} team rows have no current country, so they stay in the "
            "totals but not on the map."
        )
    else:
        finding(
            f"Every one of the {len(by_country)} countries in view can be placed on the map; no team "
            "rows in this selection lack a current country."
        )

note(
    "Countries are summed over the years in view, which is a count of medals, not of people: "
    "population and GDP are never summed across years anywhere in this app."
)
