"""Country comparison: two to five countries over time, raw and per million people."""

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
    "Country comparison",
    "Compare countries over time",
    "Pick two to five countries and follow their medals and their medals per million people across Games. "
    "The Country filter in the sidebar does not apply here: the selection is made below.",
)

if frame.empty:
    empty_state("No rows match these filters. Widen the year range or clear a filter in the sidebar.")
    st.stop()

countries = datalib.country_games(frame)
if countries.empty:
    empty_state("No country has a medal in this selection, so there is nothing to compare.")
    st.stop()

ranked = (
    countries.groupby("name_common", as_index=False)[measure]
    .sum()
    .sort_values(measure, ascending=False)
)
options = list(ranked["name_common"])
default = options[:3]
picked = st.multiselect(
    "Countries (2 to 5)",
    options=options,
    default=default,
    max_selections=5,
    help="Defaults to the three strongest countries in the current year range.",
)

if len(picked) < 2:
    empty_state("Pick at least two countries to compare.")
    st.stop()

selected = countries.loc[countries["name_common"].isin(picked)].copy()
selected = datalib.add_rates(selected, measure)

section(f"{measure_label} per Games")

st.plotly_chart(
    charts.compare_series(
        selected,
        measure,
        measure_label,
        measure,
        f"{measure_label} (count)",
        f"{measure_label} at each Games",
        animate=True,
    ),
    width="stretch",
    config={"displayModeBar": False, "responsive": True},
    key="compare_raw",
)

totals = selected.groupby("name_common", as_index=False)[measure].sum().sort_values(measure, ascending=False)
leader = totals.iloc[0]
runner = totals.iloc[1] if len(totals) > 1 else None
gap_text = (
    f", {int(leader[measure]) - int(runner[measure])} more than {runner['name_common']}"
    if runner is not None
    else ""
)
finding(
    f"{leader['name_common']} leads this group with {int(leader[measure]):,} {measure_label.lower()} "
    f"over {int(selected['games_year'].nunique())} Games{gap_text}."
)

section("Medals per million people, per Games")

st.plotly_chart(
    charts.compare_series(
        selected,
        measure,
        measure_label,
        "per_million",
        "Medals per million people (count)",
        "Medals per million people at each Games",
    ),
    width="stretch",
    config={"displayModeBar": False, "responsive": True},
    key="compare_rate",
)

rated = selected.dropna(subset=["per_million"])
if rated.empty:
    finding("None of these countries has a population value in the selected years, so per-capita rates cannot be shown.")
else:
    best = rated.loc[rated["per_million"].idxmax()]
    finding(
        f"The highest per-million value in this group is {best['name_common']} at the "
        f"{int(best['games_year'])} Games with {float(best['per_million']):.2f} medals per million people."
    )
note(
    "Rates are per Games, never averaged across years: a country with no population value for a Games "
    f"has a gap there. {int(selected['population'].isna().sum())} of {len(selected)} country-Games in "
    "view have no population value."
)

section("Summary for the years in view")

summary = selected.groupby("name_common", as_index=False).agg(
    medals=(measure, "sum"),
    gold=("gold", "sum"),
    silver=("silver", "sum"),
    bronze=("bronze", "sum"),
    games=("games_year", "nunique"),
)
latest_population = (
    selected.dropna(subset=["population"]).sort_values("games_year").groupby("name_common").tail(1)
)
latest_population = latest_population[["name_common", "games_year", "population", "gdp_usd"]].rename(
    columns={
        "games_year": "latest Games with data",
        "population": "population at that Games",
        "gdp_usd": "GDP at that Games (US$)",
    }
)
summary = summary.merge(latest_population, on="name_common", how="left").sort_values("medals", ascending=False)
st.dataframe(
    summary,
    width="stretch",
    hide_index=True,
    column_config={
        "population at that Games": st.column_config.NumberColumn(format="localized"),
        "GDP at that Games (US$)": st.column_config.NumberColumn(format="localized"),
    },
)
note(
    "Population and GDP are shown for the most recent Games with a value, not summed across years: "
    "adding up yearly populations would count the same people many times."
)
