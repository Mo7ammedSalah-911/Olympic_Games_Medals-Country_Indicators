"""Sidebar filters shared by every page.

The filters live in one plain Session State dictionary (``filter_state``), and
the widgets read their starting value from it. That keeps them stable when the
reader moves between pages: the widget keys are stable, and any page that has
not drawn a widget yet starts from the stored value instead of resetting it.

Nothing is reset silently: a "Reset filters" button clears the state and the
active filters are always shown in the sidebar.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st




from components.layout import chip
from data import MEASURES, default_min_population

STATE = "filter_state"
WIDGET = "w_{field}"


def game_years(medals: pd.DataFrame) -> list[int]:
    """Every Games year present in the data, ascending."""
    return sorted(int(year) for year in medals["games_year"].dropna().unique())


def initial_state(medals: pd.DataFrame) -> dict:
    """The default filter state: every Games, every region, every country."""
    years = game_years(medals)
    return {
        "years": (years[0], years[-1]),
        "regions": [],
        "subregions": [],
        "countries": [],
        "measure_label": "Total medals",
        "include_historical": True,
        "min_population": default_min_population(),
    }


def state(medals: pd.DataFrame) -> dict:
    """The stored filter state, created on first use."""
    if STATE not in st.session_state:
        st.session_state[STATE] = initial_state(medals)
    return st.session_state[STATE]


def _sync(field: str):
    """Copy one widget's value into the stored filter state."""

    def callback() -> None:
        st.session_state[STATE][field] = st.session_state[WIDGET.format(field=field)]

    return callback


def _sync_regions() -> None:
    """A new region selection clears subregions that no longer belong to it."""
    st.session_state[STATE]["regions"] = st.session_state[WIDGET.format(field="regions")]
    st.session_state[STATE]["subregions"] = []
    st.session_state.pop(WIDGET.format(field="subregions"), None)


def reset_filters() -> None:
    """Put every filter back to its default; used as a button callback."""
    medals = st.session_state.get("_medals_for_reset")
    if medals is not None:
        st.session_state[STATE] = initial_state(medals)
    for key in [key for key in st.session_state if key.startswith("w_")]:
        del st.session_state[key]


def _subregion_options(regions: list[str], medals: pd.DataFrame) -> list[str]:
    frame = medals.loc[medals["subregion"] != ""]
    if regions:
        frame = frame.loc[frame["region"].isin(regions)]
    return sorted(frame["subregion"].unique())


def _short_measure(label: str) -> str:
    """The chip text: "Total" instead of "Total medals", so four chips fit one row."""
    return "Total" if label == "Total medals" else label


def _side_head(title: str, intro: str) -> None:
    """The column's own heading: uppercase, small, with one line of explanation."""
    st.markdown(
        f'<div class="side-head">{title}</div><div class="side-intro">{intro}</div>',
        unsafe_allow_html=True,
    )


def _side_group(title: str) -> None:
    """A small uppercase heading for one group of controls."""
    st.markdown(f'<div class="side-group">{title}</div>', unsafe_allow_html=True)


def _side_rule() -> None:
    """A hairline divider between two groups in the sidebar."""
    st.markdown('<div class="side-rule"></div>', unsafe_allow_html=True)


def sidebar(medals: pd.DataFrame) -> dict:
    """Draw the filters in the sidebar and return the filter dictionary."""
    st.session_state["_medals_for_reset"] = medals
    values = state(medals)
    years = game_years(medals)

    with st.sidebar:
        st.markdown('<div class="brand"><b>Olympic Atlas</b><span>Medals and country indicators</span></div>', unsafe_allow_html=True)
        st.segmented_control(
            "Theme",
            options=["dark", "light"],
            format_func={"dark": "🌙 Dark", "light": "☀️ Light"}.get,
            default=st.session_state.get("ui_theme", "dark"),
            key="theme_pick",
            required=True,
            on_change=lambda: st.session_state.update(ui_theme=st.session_state["theme_pick"]),
        )
        summary = st.container()

        if values["years"][0] not in years or values["years"][1] not in years:
            values["years"] = (years[0], years[-1])

        with st.expander("Years", icon=":material/calendar_month:", expanded=True):
            st.select_slider(
                "Games year range",
                options=years,
                value=values["years"],
                key=WIDGET.format(field="years"),
                on_change=_sync("years"),
                help="Every Games edition between the two years, inclusive.",
            )

        with st.expander("Geography", icon=":material/public:", expanded=True):
            regions = sorted(medals.loc[medals["region"] != "", "region"].unique())
            values["regions"] = [region for region in values["regions"] if region in regions]
            st.multiselect(
                "Region",
                options=regions,
                default=values["regions"],
                key=WIDGET.format(field="regions"),
                on_change=_sync_regions,
                placeholder="All regions",
                help=(
                    "Leave empty for every region. Teams without a current country have no region, "
                    "so they drop out of a region filter."
                ),
            )

            subregions = _subregion_options(values["regions"], medals)
            values["subregions"] = [value for value in values["subregions"] if value in subregions]
            st.multiselect(
                "Subregion",
                options=subregions,
                default=values["subregions"],
                key=WIDGET.format(field="subregions"),
                on_change=_sync("subregions"),
                placeholder="All subregions",
                help="Options follow the regions you picked.",
            )

            countries = sorted(medals.loc[medals["name_common"] != "", "name_common"].unique())
            values["countries"] = [country for country in values["countries"] if country in countries]
            st.multiselect(
                "Country",
                options=countries,
                default=values["countries"],
                key=WIDGET.format(field="countries"),
                on_change=_sync("countries"),
                placeholder="All countries",
                help=(
                    "Country names as they appear in the final table; historical teams have no "
                    "country row."
                ),
            )

        with st.expander("Medal type", icon=":material/military_tech:", expanded=False):
            st.segmented_control(
                "Medal type",
                options=list(MEASURES),
                format_func=_short_measure,
                default=values["measure_label"],
                key=WIDGET.format(field="measure"),
                on_change=_sync("measure"),
                required=True,
                help="Totals use the project's total_calc column.",
            )

        with st.expander("Advanced options", icon=":material/tune:", expanded=False):
            st.toggle(
                "Historical teams",
                value=values["include_historical"],
                key=WIDGET.format(field="historical"),
                on_change=_sync("historical"),
                help=(
                    "Teams with no current country (Soviet Union, Czechoslovakia, Unified Team and "
                    "similar) have no indicator row. Off removes them from every chart and total."
                ),
            )

            st.number_input(
                "Minimum population",
                min_value=0,
                max_value=2_000_000_000,
                step=100_000,
                value=int(values["min_population"]),
                format="%d",
                key=WIDGET.format(field="min_population"),
                on_change=_sync("min_population"),
                help=(
                    "Countries below this population are left out of the medals-per-million "
                    f"ranking. Default {default_min_population():,} comes from config.yaml "
                    "(thresholds.min_population_for_ranking)."
                ),
            )

        st.button("Reset filters", on_click=reset_filters, width="stretch")

        active = current(medals)
        with summary:
            _active_filters(active, medals)

    return active


def current(medals: pd.DataFrame | None = None) -> dict:
    """Read the stored filter state as the dictionary the pages consume."""
    if STATE not in st.session_state:
        if medals is None:
            import data as datalib

            medals = datalib.load_medals()
        st.session_state[STATE] = initial_state(medals)
    values = st.session_state[STATE]
    measure_label = values.get("measure_label") or "Total medals"
    if measure_label not in MEASURES:
        measure_label = "Total medals"
    return {
        "years": tuple(values["years"]),
        "regions": list(values["regions"]),
        "subregions": list(values["subregions"]),
        "countries": list(values["countries"]),
        "measure_label": measure_label,
        "measure": MEASURES[measure_label],
        "include_historical": bool(values["include_historical"]),
        "min_population": int(values["min_population"]),
    }


def _active_filters(filters: dict, medals: pd.DataFrame) -> None:
    """Show which filters are narrowing the view, and how many rows are in view."""
    defaults = initial_state(medals)
    chips = []
    if filters["years"] != defaults["years"]:
        chips.append(chip(f"Years {filters['years'][0]}-{filters['years'][1]}"))
    for value in filters["regions"]:
        chips.append(chip(f"Region: {value}"))
    for value in filters["subregions"]:
        chips.append(chip(f"Subregion: {value}"))
    for value in filters["countries"]:
        chips.append(chip(f"Country: {value}"))
    if filters["measure_label"] != "Total medals":
        chips.append(chip(f"Measure: {filters['measure_label']}"))
    if not filters["include_historical"]:
        chips.append(chip("Historical teams hidden"))
    if filters["min_population"] != defaults["min_population"]:
        chips.append(chip(f"Min population: {filters['min_population']:,}"))

    rows = len(apply(medals, filters))
    st.markdown(
        "<div style='margin-top:0.6rem'>"
        + ("".join(chips) if chips else chip("No filters: all Games, all teams", muted=True))
        + "</div>",
        unsafe_allow_html=True,
    )
    st.caption(f"{rows:,} of {len(medals):,} team rows in view")


def apply(medals: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """Apply the shared filters to the team-level medal table."""
    start, end = filters["years"]
    frame = medals.loc[medals["games_year"].between(start, end)]
    if filters["regions"]:
        frame = frame.loc[frame["region"].isin(filters["regions"])]
    if filters["subregions"]:
        frame = frame.loc[frame["subregion"].isin(filters["subregions"])]
    if filters["countries"]:
        frame = frame.loc[frame["name_common"].isin(filters["countries"])]
    if not filters["include_historical"]:
        frame = frame.loc[frame["has_country"]]
    return frame

