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

# A hot reload can leave a half-initialised package behind: the watcher clears
# ``components.layout`` from sys.modules while ``components`` itself stays cached,
# and the next rerun dies with KeyError: 'components.layout'. Dropping the whole
# package at the start of every run makes the imports below always build it
# completely, whatever the watcher did in between.
for _stale in [name for name in sys.modules if name == "components" or name.startswith("components.")]:
    del sys.modules[_stale]

import streamlit as st  # noqa: E402  (import after the path fix on purpose)

from components import filters as filter_bar  # noqa: E402
from components import audio as ambience_control  # noqa: E402
from components import resizer  # noqa: E402
from components.layout import inject_css  # noqa: E402
from data import load_medals  # noqa: E402

st.set_page_config(
    page_title="Olympic Games Medals | Country indicators",
    page_icon="🏅",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Streamlit's own widgets and tables take their colours from the server config.
# It is one setting for the whole server, so it follows the latest viewer.
def sync_native_theme() -> None:
    light = st.session_state.get("ui_theme") == "light"
    wanted = {
        "theme.base": "light" if light else "dark",
        "theme.primaryColor": "#5B3FD6" if light else "#2FBF8A",
        "theme.backgroundColor": "#F6F4FD" if light else "#0C1A17",
        "theme.secondaryBackgroundColor": "#FFFFFF" if light else "#12251F",
        "theme.textColor": "#1E1640" if light else "#F4F1E6",
    }
    if any(st.get_option(key) != value for key, value in wanted.items()):
        for key, value in wanted.items():
            st._config.set_option(key, value)
        st.rerun()


sync_native_theme()
inject_css()

pages = [
    st.Page("pages/Overview.py", title="Overview", url_path="overview", default=True),
    st.Page("pages/Egypt case study.py", title="Egypt", url_path="egypt"),
    st.Page("pages/Wealth and population.py", title="Wealth", url_path="wealth"),
    st.Page("pages/Country comparison.py", title="Compare", url_path="compare"),
    st.Page("pages/Explore the Games.py", title="Explore", url_path="explore"),
    st.Page("pages/Data quality.py", title="Data quality", url_path="quality"),
    st.Page("pages/Data explorer.py", title="Explorer", url_path="explorer"),
]

# st.navigation draws the sidebar list itself; each page is titled explicitly
# above, so the labels come from these titles rather than from file names.
page = st.navigation(pages, position="hidden")
st.session_state["current_page"] = page.title
page.run()

# The sidebar can be dragged wider; the grip and the stored width are re-applied
# after every rerun. The music control stays pinned where it can be found.
resizer.install()
ambience_control.ambience()

with st.sidebar:
    with st.expander("About this dashboard", icon=":material/info:"):
        st.caption(
            "Source: Wikipedia medal tables, REST Countries and World Bank indicators, "
            "all rebuilt by this project's pipeline. Figures are read from data/final "
            "and reports, never typed in."
        )
        st.caption(
            "Music: Generic Trailer Music by Emma_MA, CC0 1.0. Off until you press it."
        )
