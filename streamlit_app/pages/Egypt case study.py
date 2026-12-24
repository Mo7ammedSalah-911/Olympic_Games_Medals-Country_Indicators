"""Egypt case study: medals across Games, medal mix, timeline and indicator context."""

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
from components.layout import inject_css, empty_state, finding, note, page_header, section  # noqa: E402

inject_css()
topnav.render()

medals = datalib.load_medals()
filters = filter_bar.sidebar(medals)
measure = filters["measure"]
measure_label = filters["measure_label"]
egypt = datalib.load_egypt()
start, end = filters["years"]
view = egypt.loc[egypt["games_year"].between(start, end)].sort_values("games_year")

page_header(
    "Egypt case study",
    "Egypt at the Summer Games",
    "Egypt's medals, its medal mix and the population and GDP around each Games. "
    "The country and region filters do not apply here: this page is always Egypt.",
)

if view.empty:
    empty_state(
        "Egypt does not appear in the selected year range. Widen the Games year range in the sidebar."
    )
    st.stop()

with_population = view.dropna(subset=["population"])
with_population = with_population.assign(
    per_million=with_population["total_calc"] / (with_population["population"] / 1_000_000)
)

kpi_cards(
    [
        {
            "label": measure_label,
            "value": int(view[measure].sum()),
            "note": f"across {len(view)} Games in view",
        },
        {
            "label": "Gold medals",
            "value": int(view["gold"].sum()),
            "tone": "gold",
            "note": f"{int(view['gold'].sum())} of {int(view['total_calc'].sum())} medals",
        },
        {
            "label": "Best Games",
            "value": int(view.loc[view["total_calc"].idxmax(), "games_year"]),
            "group": False,
            "note": f"{int(view['total_calc'].max())} medals",
        },
        {
            "label": "Games with indicators",
            "value": int(len(with_population)),
            "note": "population and GDP exist from 1960",
        },
    ]
)

st.plotly_chart(
    charts.egypt_medals(view, measure, measure_label),
    width="stretch",
    config={"displayModeBar": False, "responsive": True},
    key="egypt_required",
)
best = view.loc[view[measure].idxmax()]
finding(
    f"Egypt won {int(view[measure].sum()):,} {measure_label.lower()} in {len(view)} Games between "
    f"{int(view['games_year'].min())} and {int(view['games_year'].max())}; the best edition is "
    f"{int(best['games_year'])} with {int(best[measure])}."
)

note(
    "1960 is the United Arab Republic entry: Egypt competed together with Syria, and the pipeline maps "
    "that team to Egypt. It is the only row in this table whose team name is not 'Egypt'."
)

section("Medal mix")

st.plotly_chart(
    charts.egypt_breakdown(view),
    width="stretch",
    config={"displayModeBar": False, "responsive": True},
    key="egypt_breakdown",
)
gold_share = float(view["gold"].sum()) / float(view["total_calc"].sum()) * 100 if view["total_calc"].sum() else 0
finding(
    f"Gold is {gold_share:.0f}% of Egypt's medals in view ({int(view['gold'].sum())} of "
    f"{int(view['total_calc'].sum())}), with silver {int(view['silver'].sum())} and bronze "
    f"{int(view['bronze'].sum())}."
)

section("Timeline")

st.plotly_chart(
    charts.egypt_timeline(view),
    width="stretch",
    config={"displayModeBar": False, "responsive": True},
    key="egypt_timeline",
)
finding(
    f"Egypt entered {len(view)} of the {int(end) - int(start) + 1} years in range: the gaps are Games "
    "Egypt did not take part in or won no medals at, not missing rows."
)

section("Population and GDP context")

note(
    "World Bank indicators start in 1960, so Games before that show a gap, not a zero. "
    "Each point uses the value for the year the Games were held."
)

left, right = st.columns(2, gap="medium")
with left:
    st.plotly_chart(
        charts.egypt_context(view, "population", "Population", "People", charts.ACCENT),
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
        key="egypt_pop",
    )
with right:
    st.plotly_chart(
        charts.egypt_context(view, "gdp_usd", "GDP (current US$)", "US dollars", charts.GOLD),
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
        key="egypt_gdp",
    )

st.plotly_chart(
    charts.egypt_context(
        with_population, "per_million", "Medals per million people", "Medals per million", charts.SILVER
    ),
    width="stretch",
    config={"displayModeBar": False, "responsive": True},
    key="egypt_rate",
)
if with_population.empty:
    finding("No Games in view has a population value, so medals per million cannot be computed.")
else:
    latest = with_population.iloc[-1]
    finding(
        f"At the {int(latest['games_year'])} Games Egypt won {float(latest['per_million']):.2f} medals "
        f"per million people ({int(latest['total_calc'])} medals for {datalib.format_count(latest['population'])} "
        "people)."
    )

note(
    f"Population and GDP are missing for {int(view['population'].isna().sum())} of the {len(view)} Games "
    "in view; those Games are excluded from the per-million line and shown as 'No data' elsewhere."
)
