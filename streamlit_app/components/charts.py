"""Plotly chart builders sharing one dark template.

Plotly does the drawing; JavaScript is only used for the KPI count-up. Charts
never animate on their own: the animated ones start on the first Games and wait
for the reader to press Play, which is what ``prefers-reduced-motion`` asks for.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

BG = "#080C18"
CARD = "#121A2C"
TEXT = "#F5F7FF"
MUTED = "#9AA6C4"
ACCENT = "#6C8CFF"
ACCENT_2 = "#A78BFA"
GOLD = "#F4C95D"
MINT = "#5EEAD4"
ROSE = "#FB7185"
SILVER = "#C7CEDD"
BRONZE = "#CF8A53"

CATEGORICAL = [ACCENT, GOLD, MINT, ACCENT_2, ROSE, "#8FB8FF", "#F0A868", "#6EE7B7"]
MEDAL_COLORS = {"gold": GOLD, "silver": SILVER, "bronze": BRONZE, "total_calc": ACCENT}
GRID = "rgba(154,166,196,0.15)"
AXIS_LINE = "rgba(154,166,196,0.32)"

FONT_FAMILY = (
    '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
)
TITLE_FONT_FAMILY = (
    '"Iowan Old Style", "Palatino Linotype", "Book Antiqua", Palatino, Georgia, serif'
)


MEDAL_LOG_TICKS = [1, 2, 5, 10, 20, 50, 100, 200]


def year_ticks(years, max_labels: int = 11) -> list[int]:
    """Thin out year ticks so labels never collide on a narrow screen."""
    values = [int(year) for year in years]
    if not values:
        return []
    step = max(1, -(-len(values) // max_labels))
    ticks = values[::step]
    if ticks[-1] != values[-1]:
        ticks.append(values[-1])
    return ticks


def _template() -> go.layout.Template:
    """One template for every chart in the app."""
    axis = dict(
        gridcolor=GRID,
        zerolinecolor=AXIS_LINE,
        linecolor=AXIS_LINE,
        tickfont=dict(color=MUTED, size=12),
        title=dict(font=dict(color=MUTED, size=12)),
        automargin=True,
    )
    return go.layout.Template(
        layout=go.Layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family=FONT_FAMILY, color=TEXT, size=13),
            colorway=CATEGORICAL,
            xaxis=axis,
            yaxis=axis,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                x=0,
                bgcolor="rgba(0,0,0,0)",
                font=dict(color=TEXT, size=12),
            ),
            hoverlabel=dict(bgcolor=CARD, bordercolor=ACCENT, font=dict(color=TEXT, size=12)),
            margin=dict(l=8, r=26, t=74, b=14),
            title=dict(font=dict(size=17, color=TEXT, family=TITLE_FONT_FAMILY), x=0, xanchor="left"),
            geo=dict(
                bgcolor="rgba(0,0,0,0)",
                showframe=False,
                showcoastlines=False,
                showcountries=True,
                countrycolor="rgba(154,164,191,0.25)",
                landcolor="#18223a",
                oceancolor="rgba(0,0,0,0)",
                lakecolor=BG,
            ),
            coloraxis=dict(colorbar=dict(outlinewidth=0, tickfont=dict(color=MUTED, size=11))),
        )
    )


def finish(
    figure: go.Figure,
    title: str,
    x_title: str | None = None,
    y_title: str | None = None,
    height: int = 380,
    show_legend: bool = True,
    hovermode: str = "closest",
    margin_top: int = 74,
) -> go.Figure:
    """Apply the shared template and the titles/units every chart needs."""
    figure.update_layout(template=_template(), title_text=title, height=height, hovermode=hovermode)
    figure.update_layout(margin=dict(l=8, r=26, t=margin_top, b=14))
    if x_title:
        figure.update_xaxes(title_text=x_title)
    if y_title:
        figure.update_yaxes(title_text=y_title)
    figure.update_layout(showlegend=show_legend)
    return figure


def pad_year_axis(figure: go.Figure, years) -> None:
    """Leave room at both ends so the first and last year labels are never clipped."""
    values = sorted(int(year) for year in years)
    if not values:
        return
    span = max(values[-1] - values[0], 1)
    figure.update_xaxes(range=[values[0] - span * 0.03, values[-1] + span * 0.05])


def _animation_controls(years: list[int], frame_ms: int = 650, label: str = "Games year") -> dict:
    """Play and pause buttons plus a year slider for a frame-based chart."""
    buttons = [
        dict(
            label="Play",
            method="animate",
            args=[
                None,
                dict(
                    frame=dict(duration=frame_ms, redraw=True),
                    transition=dict(duration=250, easing="cubic-in-out"),
                    fromcurrent=True,
                ),
            ],
        ),
        dict(
            label="Pause",
            method="animate",
            args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate", transition=dict(duration=0))],
        ),
    ]
    steps = [
        dict(
            method="animate",
            label=str(year),
            args=[
                [str(year)],
                dict(frame=dict(duration=250, redraw=True), mode="immediate", transition=dict(duration=200)),
            ],
        )
        for year in years
    ]
    return dict(
        updatemenus=[
            dict(
                type="buttons",
                direction="left",
                showactive=False,
                x=0,
                y=1.30,
                xanchor="left",
                yanchor="top",
                pad=dict(r=6, t=2),
                bgcolor=CARD,
                bordercolor="rgba(79,140,255,0.45)",
                font=dict(color=TEXT, size=12),
                buttons=buttons,
            )
        ],
        sliders=[
            dict(
                active=0,
                x=0.0,
                len=1.0,
                y=1.06,
                xanchor="left",
                yanchor="top",
                currentvalue=dict(prefix=f"{label}: ", font=dict(color=TEXT, size=12)),
                font=dict(color=MUTED, size=10),
                bgcolor=CARD,
                bordercolor="rgba(154,164,191,0.3)",
                ticklen=3,
                steps=steps,
            )
        ],
    )


# --------------------------------------------------------------------------- #
# Overview
# --------------------------------------------------------------------------- #
def medals_over_time(totals: pd.DataFrame, measure: str, measure_label: str) -> go.Figure:
    """Medals won at each Games, in the medals measure the sidebar selects."""
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=totals["games_year"],
            y=totals[measure],
            mode="lines+markers",
            name=measure_label,
            line=dict(color=ACCENT, width=2.4, shape="linear"),
            marker=dict(size=7, color=ACCENT, line=dict(color=BG, width=1)),
            fill="tozeroy",
            fillcolor="rgba(108,140,255,0.18)",
            customdata=np.stack([totals["held_year"]], axis=-1),
            hovertemplate=(
                "Games %{x}<br>Held %{customdata[0]}<br>"
                + measure_label
                + ": %{y:,}<extra></extra>"
            ),
        )
    )
    figure.update_xaxes(tickmode="array", tickvals=year_ticks(totals["games_year"]))
    pad_year_axis(figure, totals["games_year"])
    return finish(
        figure,
        f"{measure_label} awarded at each Summer Games",
        "Games year",
        f"{measure_label} (count)",
        height=360,
    )


def top_countries_bar(frame: pd.DataFrame, measure: str, measure_label: str, top_n: int = 15) -> go.Figure:
    """Top countries by medals over the filtered range, biggest at the top."""
    top = frame.nlargest(top_n, measure).sort_values(measure)
    colors = [ACCENT] * len(top)
    if len(colors):
        colors[-1] = GOLD
    figure = go.Figure(
        go.Bar(
            x=top[measure],
            y=top["name_common"],
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            text=[f"{int(value):,}" for value in top[measure]],
            textposition="outside",
            textfont=dict(color=MUTED, size=11),
            customdata=np.stack([top["country_code"]], axis=-1),
            hovertemplate="%{y} (%{customdata[0]})<br>" + measure_label + ": %{x:,}<extra></extra>",
        )
    )
    figure.update_yaxes(showgrid=False)
    return finish(
        figure,
        f"Top {len(top)} countries by {measure_label.lower()}",
        f"{measure_label} (count)",
        None,
        height=max(360, 26 * len(top) + 90),
        show_legend=False,
    )


def world_map(frame: pd.DataFrame, measure: str, measure_label: str) -> go.Figure:
    """Medals per country on a world map, coloured by the selected measure."""
    figure = go.Figure(
        go.Choropleth(
            locations=frame["country_code"],
            z=frame[measure],
            customdata=np.stack([frame["name_common"]], axis=-1),
            locationmode="ISO-3",
            colorscale=[[0, "#141d33"], [0.35, "#2E4C9A"], [0.7, ACCENT], [1, GOLD]],
            marker_line_color=BG,
            marker_line_width=0.6,
            colorbar=dict(title=dict(text=f"{measure_label} (count)", font=dict(color=MUTED, size=11))),
            hovertemplate="%{customdata[0]} (%{location})<br>" + measure_label + ": %{z:,}<extra></extra>",
        )
    )
    figure.update_layout(
        geo=dict(projection_type="natural earth", showland=True, lataxis_range=[-58, 84])
    )
    return finish(figure, f"{measure_label} by country over the selected Games", None, None, height=430)


# --------------------------------------------------------------------------- #
# Egypt case study
# --------------------------------------------------------------------------- #
def egypt_medals(egypt: pd.DataFrame, measure: str, measure_label: str) -> go.Figure:
    """Required chart: Egypt's medals at each Games it entered."""
    data = egypt.sort_values("games_year")
    colors = [GOLD if year == 1960 else ACCENT for year in data["games_year"]]
    figure = go.Figure(
        go.Bar(
            x=data["games_year"],
            y=data[measure],
            marker=dict(color=colors, line=dict(width=0)),
            text=[f"{int(value):,}" for value in data[measure]],
            textposition="outside",
            textfont=dict(color=MUTED, size=11),
            customdata=np.stack([data["team_original"].astype(str)], axis=-1),
            hovertemplate="Games %{x}<br>Team: %{customdata[0]}<br>"
            + measure_label
            + ": %{y:,}<extra></extra>",
        )
    )
    if (data["games_year"] == 1960).any():
        row = data.loc[data["games_year"] == 1960].iloc[0]
        figure.add_annotation(
            x=1960,
            y=float(row[measure]),
            text="1960: United Arab Republic",
            showarrow=True,
            arrowhead=2,
            arrowcolor=GOLD,
            ax=42,
            ay=-42,
            font=dict(color=GOLD, size=11),
            bgcolor="rgba(20,27,45,0.92)",
            bordercolor=GOLD,
            borderwidth=1,
        )
    figure.update_xaxes(tickmode="array", tickvals=year_ticks(data["games_year"]))
    pad_year_axis(figure, data["games_year"])
    return finish(
        figure,
        f"Egypt: {measure_label.lower()} at each Summer Games",
        "Games year",
        f"{measure_label} (count)",
        height=380,
        show_legend=False,
    )


def egypt_breakdown(egypt: pd.DataFrame) -> go.Figure:
    """Gold, silver and bronze for Egypt, stacked per Games."""
    data = egypt.sort_values("games_year")
    figure = go.Figure()
    for column, label in (("gold", "Gold"), ("silver", "Silver"), ("bronze", "Bronze")):
        figure.add_trace(
            go.Bar(
                x=data["games_year"],
                y=data[column],
                name=label,
                marker=dict(color=MEDAL_COLORS[column], line=dict(width=0)),
                hovertemplate=f"Games %{{x}}<br>{label}: %{{y:,}}<extra></extra>",
            )
        )
    figure.update_layout(barmode="stack")
    figure.update_xaxes(tickmode="array", tickvals=year_ticks(data["games_year"]))
    pad_year_axis(figure, data["games_year"])
    return finish(
        figure,
        "Egypt: medal type breakdown",
        "Games year",
        "Medals (count)",
        height=340,
    )


def egypt_timeline(egypt: pd.DataFrame) -> go.Figure:
    """Egypt's Games on a timeline, marking the 1960 United Arab Republic entry."""
    data = egypt.sort_values("games_year")
    labels = [
        "United Arab Republic" if "Arab Republic" in str(team) else str(team)
        for team in data["team_original"]
    ]
    figure = go.Figure(
        go.Scatter(
            x=data["games_year"],
            y=[1] * len(data),
            mode="markers+text",
            marker=dict(
                size=16,
                color=[GOLD if year == 1960 else ACCENT for year in data["games_year"]],
                line=dict(color=BG, width=2),
            ),
            text=[str(year) for year in data["games_year"]],
            textposition="top center",
            textfont=dict(color=MUTED, size=10),
            customdata=np.stack([labels, data["total_calc"]], axis=-1),
            hovertemplate="Games %{x}<br>Team: %{customdata[0]}<br>Total medals: %{customdata[1]:,}<extra></extra>",
        )
    )
    figure.update_yaxes(visible=False, range=[0.6, 1.6])
    figure.update_xaxes(tickmode="array", tickvals=year_ticks(data["games_year"]))
    pad_year_axis(figure, data["games_year"])
    figure.add_annotation(
        x=1960,
        y=1.28,
        text="1960 United Arab Republic (Egypt and Syria)",
        showarrow=True,
        arrowhead=2,
        arrowcolor=GOLD,
        ax=0,
        ay=-34,
        font=dict(color=GOLD, size=11),
    )
    return finish(
        figure,
        "Egypt's Games timeline",
        "Games year",
        None,
        height=250,
        show_legend=False,
    )


def egypt_context(egypt: pd.DataFrame, column: str, label: str, unit: str, color: str) -> go.Figure:
    """Population or GDP at each Games; gaps stay visible instead of becoming zero."""
    data = egypt.sort_values("games_year")
    figure = go.Figure(
        go.Scatter(
            x=data["games_year"],
            y=data[column],
            mode="lines+markers",
            connectgaps=False,
            line=dict(color=color, width=2.2),
            marker=dict(size=7, color=color, line=dict(color=BG, width=1)),
            hovertemplate="Games %{x}<br>" + label + ": %{y:,}<extra></extra>",
        )
    )
    figure.update_xaxes(tickmode="array", tickvals=year_ticks(data["games_year"]))
    pad_year_axis(figure, data["games_year"])
    return finish(figure, label, "Games year", unit, height=280, show_legend=False)


# --------------------------------------------------------------------------- #
# Wealth and population
# --------------------------------------------------------------------------- #
def medals_vs_gdp(frame: pd.DataFrame, measure: str, measure_label: str, year: int) -> go.Figure:
    """Required chart: medals against GDP for one Games, both axes logarithmic."""
    data = frame.dropna(subset=["gdp_usd", measure])
    data = data.loc[(data["gdp_usd"] > 0) & (data[measure] > 0)]
    figure = go.Figure(
        go.Scatter(
            x=data["gdp_usd"],
            y=data[measure],
            mode="markers",
            marker=dict(
                size=10,
                color=ACCENT,
                opacity=0.75,
                line=dict(color=BG, width=1),
            ),
            text=data["name_common"],
            customdata=np.stack(
                [
                    data["name_common"],
                    data["population"].fillna(0),
                    data[measure],
                ],
                axis=-1,
            ),
            hovertemplate=(
                "%{customdata[0]}<br>GDP: $%{x:,.0f}<br>"
                + measure_label
                + ": %{customdata[2]:,}<br>Population: %{customdata[1]:,.0f}<extra></extra>"
            ),
        )
    )
    top = data.nlargest(4, measure)
    for position, row in enumerate(top.itertuples()):
        # Annotations on log axes are positioned in log10 coordinates.
        figure.add_annotation(
            x=float(np.log10(row.gdp_usd)),
            y=float(np.log10(getattr(row, measure))),
            text=row.name_common,
            showarrow=False,
            xshift=8,
            yshift=10 if position % 2 == 0 else -14,
            font=dict(color=MUTED, size=10),
        )
    figure.update_xaxes(type="log", title_text="GDP (current US$, log scale)")
    figure.update_yaxes(
        type="log",
        title_text=f"{measure_label} (count, log scale)",
        tickmode="array",
        tickvals=MEDAL_LOG_TICKS,
    )
    return finish(figure, f"{measure_label} and GDP at the {year} Games", None, None, height=430, show_legend=False)


def rate_bars(top: pd.DataFrame, measure_label: str, year: int) -> go.Figure:
    """Required chart: top countries by medals per million people."""
    data = top.sort_values("per_million")
    figure = go.Figure(
        go.Bar(
            x=data["per_million"],
            y=data["name_common"],
            orientation="h",
            marker=dict(
                color=data["per_million"],
                colorscale=[[0, "#2E4C9A"], [1, GOLD]],
                line=dict(width=0),
            ),
            text=[f"{value:,.2f}" for value in data["per_million"]],
            textposition="outside",
            textfont=dict(color=MUTED, size=11),
            customdata=np.stack([data["total_calc"], data["population"]], axis=-1),
            hovertemplate=(
                "%{y}<br>Medals per million: %{x:,.2f}<br>"
                "Total medals: %{customdata[0]:,}<br>Population: %{customdata[1]:,.0f}<extra></extra>"
            ),
        )
    )
    figure.update_yaxes(showgrid=False)
    return finish(
        figure,
        f"Top {len(data)} countries by medals per million people ({year})",
        "Medals per million people (count)",
        None,
        height=max(380, 26 * len(data) + 100),
        show_legend=False,
    )


def residuals_bar(
    scored: pd.DataFrame, measure: str, measure_label: str, year: int, top_n: int = 8
) -> go.Figure:
    """Countries furthest above and below what population and GDP predict."""
    data = scored.dropna(subset=["residual_log"])
    if data.empty:
        return finish(go.Figure(), "No countries to compare", None, None, height=300)
    worst = data.nsmallest(top_n, "residual_log")
    best = data.nlargest(top_n, "residual_log")
    subset = pd.concat([worst, best]).sort_values("residual_log")
    colors = [ACCENT if value >= 0 else ROSE for value in subset["residual_log"]]
    figure = go.Figure(
        go.Bar(
            x=subset["residual_log"],
            y=subset["name_common"],
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            customdata=np.stack([subset[measure], subset["predicted_log"]], axis=-1),
            hovertemplate=(
                "%{y}<br>Log residual: %{x:,.2f}<br>"
                + measure_label
                + ": %{customdata[0]:,}<extra></extra>"
            ),
        )
    )
    figure.update_yaxes(showgrid=False)
    figure.add_vline(x=0, line=dict(color=AXIS_LINE, width=1))
    return finish(
        figure,
        f"Over and under performers at the {year} Games",
        "Log residual (above 0 = more medals than predicted)",
        None,
        height=max(340, 24 * len(subset) + 110),
        show_legend=False,
    )


# --------------------------------------------------------------------------- #
# Animated charts
# --------------------------------------------------------------------------- #
def bar_race(countries: pd.DataFrame, measure: str, measure_label: str, top_n: int = 12) -> go.Figure:
    """Animated bar race of the leading countries, with Play and Pause."""
    years = sorted(int(year) for year in countries["games_year"].unique())
    if not years:
        return finish(go.Figure(), "No Games in the current selection", None, None, height=420)
    per_year = {
        year: countries.loc[countries["games_year"] == year].nlargest(top_n, measure)
        for year in years
    }
    max_value = max(
        (float(group[measure].max()) for group in per_year.values() if not group.empty), default=1.0
    )

    def bars(year: int) -> list[go.Bar]:
        group = per_year[year].sort_values(measure)
        return [
            go.Bar(
                x=list(group[measure]),
                y=list(range(len(group))),
                orientation="h",
                marker=dict(
                    color=[GOLD if index == len(group) - 1 else ACCENT for index in range(len(group))],
                    line=dict(width=0),
                ),
                text=list(group["name_common"]),
                textposition="outside",
                textfont=dict(color=TEXT, size=11),
                customdata=np.stack([group["country_code"]], axis=-1),
                hovertemplate="%{text} (%{customdata[0]})<br>"
                + measure_label
                + ": %{x:,}<extra></extra>",
                showlegend=False,
            )
        ]

    figure = go.Figure(data=bars(years[0]), frames=[go.Frame(name=str(year), data=bars(year)) for year in years])
    figure.update_layout(**_animation_controls(years))
    figure.update_yaxes(showticklabels=False, showgrid=False, range=[-0.6, top_n - 0.4])
    figure.update_xaxes(range=[0, max_value * 1.28])
    return finish(
        figure,
        f"Bar race: top {top_n} countries per Games",
        f"{measure_label} (count)",
        None,
        height=520,
        show_legend=False,
        margin_top=150,
    )


def animated_bubble(countries: pd.DataFrame, measure: str, measure_label: str) -> go.Figure:
    """Animated medals-versus-GDP bubble chart across Games, with Play and Pause."""
    data = countries.dropna(subset=["gdp_usd", "population", measure])
    data = data.loc[(data["gdp_usd"] > 0) & (data["population"] > 0) & (data[measure] > 0)]
    years = sorted(int(year) for year in data["games_year"].unique())
    if not years:
        return finish(go.Figure(), "No Games with GDP and population data", None, None, height=420)

    def frame(year: int) -> go.Frame:
        group = data.loc[data["games_year"] == year]
        return go.Frame(
            name=str(year),
            data=[
                go.Scatter(
                    x=group["gdp_usd"],
                    y=group[measure],
                    mode="markers",
                    marker=dict(
                        size=np.sqrt(group["population"] / 1e6).clip(lower=4) * 2.6,
                        sizemode="diameter",
                        color=ACCENT,
                        opacity=0.7,
                        line=dict(color=BG, width=1),
                    ),
                    customdata=np.stack(
                        [group["name_common"], group["population"], group[measure]], axis=-1
                    ),
                    hovertemplate=(
                        "%{customdata[0]}<br>GDP: $%{x:,.0f}<br>"
                        + measure_label
                        + ": %{customdata[2]:,}<br>Population: %{customdata[1]:,.0f}<extra></extra>"
                    ),
                )
            ],
        )

    first = data.loc[data["games_year"] == years[0]]
    figure = go.Figure(
        data=[
            go.Scatter(
                x=first["gdp_usd"],
                y=first[measure],
                mode="markers",
                marker=dict(
                    size=np.sqrt(first["population"] / 1e6).clip(lower=4) * 2.6,
                    sizemode="diameter",
                    color=ACCENT,
                    opacity=0.7,
                    line=dict(color=BG, width=1),
                ),
                customdata=np.stack(
                    [first["name_common"], first["population"], first[measure]], axis=-1
                ),
                hovertemplate=(
                    "%{customdata[0]}<br>GDP: $%{x:,.0f}<br>"
                    + measure_label
                    + ": %{customdata[2]:,}<br>Population: %{customdata[1]:,.0f}<extra></extra>"
                ),
                showlegend=False,
            )
        ],
        frames=[frame(year) for year in years],
    )
    figure.update_layout(**_animation_controls(years, frame_ms=750))
    figure.update_xaxes(
        type="log",
        range=[np.log10(data["gdp_usd"].min() * 0.7), np.log10(data["gdp_usd"].max() * 1.6)],
        title_text="GDP (current US$, log scale)",
    )
    figure.update_yaxes(
        type="log",
        range=[np.log10(max(data[measure].min() * 0.7, 0.6)), np.log10(data[measure].max() * 1.6)],
        title_text=f"{measure_label} (count, log scale)",
        tickmode="array",
        tickvals=MEDAL_LOG_TICKS,
    )
    return finish(
        figure, "Bubble chart: medals and GDP by Games", None, None, height=520, show_legend=False, margin_top=150
    )


# --------------------------------------------------------------------------- #
# Country comparison and hosts
# --------------------------------------------------------------------------- #
def compare_series(
    frame: pd.DataFrame,
    measure: str,
    measure_label: str,
    value_column: str,
    y_title: str,
    title: str,
) -> go.Figure:
    """One line per selected country, each drawn only where its value exists."""
    figure = go.Figure()
    for index, (name, group) in enumerate(frame.groupby("name_common", sort=False)):
        group = group.sort_values("games_year")
        figure.add_trace(
            go.Scatter(
                x=group["games_year"],
                y=group[value_column],
                mode="lines+markers",
                name=name,
                connectgaps=False,
                line=dict(color=CATEGORICAL[index % len(CATEGORICAL)], width=2.2),
                marker=dict(size=6, line=dict(color=BG, width=1)),
                hovertemplate=f"{name}<br>Games %{{x}}<br>{y_title}: %{{y:,}}<extra></extra>",
            )
        )
    years = sorted(int(year) for year in frame["games_year"].unique())
    figure.update_xaxes(tickmode="array", tickvals=year_ticks(years))
    pad_year_axis(figure, years)
    return finish(figure, title, "Games year", y_title, height=360)


def host_share_chart(hosts: pd.DataFrame) -> go.Figure:
    """Host's medal share in its own Games against the Games before and after."""
    data = hosts.sort_values("games_year")
    labels = [f"{row.name_common} {int(row.games_year)}" for row in data.itertuples()]
    figure = go.Figure()
    for column, label, color in (
        ("share_before", "Games before", MUTED),
        ("share", "Hosted Games", GOLD),
        ("share_after", "Games after", ACCENT),
    ):
        figure.add_trace(
            go.Bar(
                x=labels,
                y=data[column] * 100,
                name=label,
                marker=dict(color=color, line=dict(width=0)),
                hovertemplate=f"{label}<br>%{{x}}<br>Medal share: %{{y:.1f}}%<extra></extra>",
            )
        )
    figure.update_layout(barmode="group")
    return finish(
        figure,
        "Host effect: medal share before, during and after hosting",
        None,
        "Share of all medals at that Games (%)",
        height=400,
    )


# --------------------------------------------------------------------------- #
# Data quality
# --------------------------------------------------------------------------- #
def missingness_chart(missing: pd.DataFrame) -> go.Figure:
    """Required chart: missing share per column before and after cleaning."""
    data = missing.sort_values("before")
    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            x=data["before"],
            y=data["column"],
            orientation="h",
            name="Before cleaning",
            marker=dict(color=MUTED, line=dict(width=0)),
            hovertemplate="%{y}<br>Before: %{x:.2f}%<extra></extra>",
        )
    )
    figure.add_trace(
        go.Bar(
            x=data["after"],
            y=data["column"],
            orientation="h",
            name="After cleaning",
            marker=dict(color=ACCENT, line=dict(width=0)),
            hovertemplate="%{y}<br>After: %{x:.2f}%<extra></extra>",
        )
    )
    figure.update_layout(barmode="group")
    figure.update_yaxes(showgrid=False)
    return finish(
        figure,
        "Missing values before and after cleaning",
        "Share of missing values (%)",
        "Medal-table column",
        height=max(320, 34 * len(data) + 110),
    )


def population_box(values: pd.DataFrame, year: int) -> go.Figure:
    """Required chart: population distribution before and after aggregate removal."""
    figure = go.Figure()
    for column, color in (
        ("Before aggregate removal", MUTED),
        ("After aggregate removal", ACCENT),
    ):
        figure.add_trace(
            go.Box(
                y=values[column].dropna(),
                name=column,
                marker=dict(color=color, size=4),
                line=dict(color=color, width=1.6),
                boxpoints="outliers",
                fillcolor="rgba(108,140,255,0.2)" if color == ACCENT else "rgba(154,166,196,0.14)",
                hovertemplate="%{y:,}<extra></extra>",
            )
        )
    figure.update_yaxes(type="log", title_text="Population (people, log scale)")
    return finish(
        figure,
        f"Population before and after aggregate removal ({year})",
        "Cleaning stage",
        None,
        height=380,
    )


def merge_chart(counts: pd.DataFrame) -> go.Figure:
    """Required chart: matched and one-side-only rows for one merge."""
    figure = go.Figure()
    palette = {"Matched": ACCENT, "Left only": GOLD, "Right only": BRONZE}
    for outcome in ("Matched", "Left only", "Right only"):
        subset = counts.loc[counts["outcome"] == outcome]
        figure.add_trace(
            go.Bar(
                x=subset["merge"],
                y=subset["rows"],
                name=outcome,
                marker=dict(color=palette[outcome], line=dict(width=0)),
                text=[f"{int(value):,}" for value in subset["rows"]],
                textposition="outside",
                textfont=dict(color=MUTED, size=11),
                hovertemplate=f"{outcome}<br>%{{x}}<br>Rows: %{{y:,}}<extra></extra>",
            )
        )
    figure.update_layout(barmode="group")
    return finish(figure, "Merge outcomes: matched and one-side-only rows", None, "Rows (count)", height=380)


def row_count_chart(counts: pd.DataFrame) -> go.Figure:
    """Raw, final and rejected rows per source."""
    figure = go.Figure()
    for column, label, color in (
        ("raw", "Raw", MUTED),
        ("final", "Final", ACCENT),
        ("rejected", "Rejected", BRONZE),
    ):
        figure.add_trace(
            go.Bar(
                x=counts["source"],
                y=counts[column],
                name=label,
                marker=dict(color=color, line=dict(width=0)),
                hovertemplate=f"{label}<br>%{{x}}<br>Rows: %{{y:,}}<extra></extra>",
            )
        )
    figure.update_layout(barmode="group")
    return finish(figure, "Row counts per source", None, "Rows (count)", height=340)
