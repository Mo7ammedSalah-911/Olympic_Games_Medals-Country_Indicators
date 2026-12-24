"""Wealth and population: medals against GDP, medals per million, and who over-performs."""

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
    "Wealth and population",
    "Do richer and larger countries win more medals?",
    "One Games at a time: medals against GDP, medals per million people, and a simple model of "
    "what population and GDP predict.",
)

if frame.empty:
    empty_state("No rows match these filters. Widen the year range or clear a filter in the sidebar.")
    st.stop()

countries = datalib.country_games(frame)
if countries.empty:
    empty_state("No country has a medal in this selection, so there is nothing to compare.")
    st.stop()

years = sorted(int(year) for year in countries["games_year"].unique())
preferred = datalib.figure_games_year()
default_year = preferred if preferred in years else years[-1]
year = st.selectbox(
    "Games year",
    options=years,
    index=years.index(default_year),
    help="Each Games is a separate cross-section: medals, GDP and population for that year only.",
)

one_games = countries.loc[countries["games_year"] == year].copy()
one_games = datalib.add_rates(one_games, measure)

section("Required chart: medals versus GDP")

with_gdp = one_games.dropna(subset=["gdp_usd", measure])
with_gdp = with_gdp.loc[(with_gdp["gdp_usd"] > 0) & (with_gdp[measure] > 0)]
if with_gdp.empty:
    empty_state(
        f"No country at the {year} Games has both a GDP value and a {measure_label.lower()} count. "
        "World Bank indicators start in 1960, so pick a later Games."
    )
else:
    st.plotly_chart(
        charts.medals_vs_gdp(one_games, measure, measure_label, year),
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
        key="wealth_required_scatter",
    )
    excluded = int(len(one_games) - len(with_gdp))
    finding(
        f"{len(with_gdp)} of {len(one_games)} countries at the {year} Games have both GDP and medals; "
        f"{excluded} are left out of the scatter for a missing or zero value."
    )
    note(
        "Both axes are logarithmic: each step on the axis multiplies by ten, so a straight cloud means "
        "a constant ratio, and countries on the same diagonal won the same medals per dollar of GDP. "
        "Log axes keep small countries visible next to the United States and China."
    )

section("Required chart: medals per million people")

top, missing_population, below_floor = datalib.top_by_rate(one_games, measure, filters["min_population"])
if top.empty:
    empty_state(
        "No country passes the minimum-population filter for this Games. Lower it in the sidebar."
    )
else:
    st.plotly_chart(
        charts.rate_bars(top, measure_label, year),
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
        key="wealth_required_rate",
    )
    leader = top.iloc[0]
    finding(
        f"{leader['name_common']} leads the {year} Games with {float(leader['per_million']):.2f} "
        f"{measure_label.lower()} per million people ({int(leader[measure])} medals); "
        f"{missing_population} countries have no population value and {below_floor} fall below the "
        f"{filters['min_population']:,} population floor."
    )
    note(
        "Population is the value for the year the Games were held and is counted once per country, "
        "never summed across years. Teams without a current country have no population row, so they "
        "cannot appear here."
    )

section("Animated: medals and GDP across Games")

st.plotly_chart(
    charts.animated_bubble(countries, measure, measure_label),
    width="stretch",
    config={"displayModeBar": False, "responsive": True},
    key="wealth_bubble",
)
bubble_years = int(countries["games_year"].nunique())
finding(
    f"Each frame is one Games: {bubble_years} editions from {int(countries['games_year'].min())} to "
    f"{int(countries['games_year'].max())}. Press Play to watch the cloud move right and up as the "
    "Games grow, or Pause on any year."
)
note(
    "Bubble size is population for that Games. Only countries with a GDP value appear: the World Bank "
    "series starts in 1960, so early frames are empty or thin."
)

section("Over and under performers")

model = datalib.fit_wealth_model(one_games, measure)
if model["frame"].empty:
    empty_state(
        "Too few countries with both GDP and population at this Games to fit the model. Pick another year."
    )
else:
    r2 = model["r2"]
    st.plotly_chart(
        charts.residuals_bar(model["frame"], measure, measure_label, year),
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
        key="wealth_residuals",
    )
    finding(
        f"A log-linear fit of {measure_label.lower()} on population and GDP uses {model['n']} countries "
        f"and explains R² = {r2:.2f} of the spread at the {year} Games."
        if r2 is not None
        else f"The fit uses {model['n']} countries; R² cannot be computed for this sample."
    )
    note(
        "Bars above zero are countries that won more medals than their population and GDP predict, bars "
        "below zero won fewer. This is descriptive only: it says nothing about cause, and it ignores "
        "sport funding, selection and single-sport dominance."
    )
