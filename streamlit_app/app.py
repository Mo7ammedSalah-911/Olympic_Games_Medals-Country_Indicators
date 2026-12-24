"""Entry point for the Olympic Games medals dashboard.

Run it with::

    streamlit run streamlit_app/app.py

The entry point draws the shared sidebar filters once, then routes to the page
the reader picked. Every page reads the same Session State, so filters survive
page changes.
"""

from __future__ import annotations

import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import streamlit as st  # noqa: E402  (import after the path fix on purpose)

from components import audio as ambience_control  # noqa: E402
from components import filters as filter_bar  # noqa: E402
from components.layout import inject_css  # noqa: E402
from data import load_medals  # noqa: E402

st.set_page_config(
    page_title="Olympic Games Medals | Country indicators",
    page_icon="🏅",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()

with st.sidebar:
    st.markdown("## 🏅 Olympic medals")
    st.caption("Summer Games 1896-2024 · medals, population and GDP")

pages = [
    st.Page("pages/1_overview.py", title="Overview", icon="🏅", url_path="overview", default=True),
    st.Page("pages/2_egypt.py", title="Egypt case study", icon="🇪🇬", url_path="egypt"),
    st.Page("pages/3_wealth.py", title="Wealth and population", icon="💹", url_path="wealth"),
    st.Page("pages/4_compare.py", title="Country comparison", icon="⚖️", url_path="compare"),
    st.Page("pages/5_explore.py", title="Explore the Games", icon="🎞️", url_path="explore"),
    st.Page("pages/6_quality.py", title="Data quality", icon="🧪", url_path="quality"),
    st.Page("pages/7_explorer.py", title="Data explorer", icon="🔎", url_path="explorer"),
]

st.navigation(pages).run()

with st.sidebar:
    st.divider()
    st.caption(
        "Source: Wikipedia medal tables, REST Countries and World Bank indicators, "
        "all rebuilt by this project's pipeline. Figures are read from data/final "
        "and reports, never typed in."
    )
    ambience_control.ambience()
    st.caption(
        "Ambience: applause by Sandermotions, CC0 1.0 (Wikimedia Commons). Silent until you press it."
    )
