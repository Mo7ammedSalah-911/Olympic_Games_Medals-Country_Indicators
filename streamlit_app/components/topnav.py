"""The horizontal page navigation above every page.

Streamlit's own top bar collapses the page links into an overflow menu as soon as
its flex container is narrow, so the bar is built here from st.page_link calls:
full labels at every width, and a wrapped row on a phone rather than a clipped one.
"""

from __future__ import annotations

import streamlit as st

NAV: list[tuple[str, str]] = [
    ("pages/Overview.py", "Overview"),
    ("pages/Egypt case study.py", "Egypt"),
    ("pages/Wealth and population.py", "Wealth"),
    ("pages/Country comparison.py", "Compare"),
    ("pages/Explore the Games.py", "Explore"),
    ("pages/Data quality.py", "Data quality"),
    ("pages/Data explorer.py", "Explorer"),
]


def render() -> None:
    """Draw the page links as one horizontal row."""
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key="topnav"):
        current = st.session_state.get("current_page", "Overview")
        for index, (path, label) in enumerate(NAV):
            key = "nav_active" if label == current else f"nav_{index}"
            with st.container(key=key, width="content"):
                st.page_link(path, label=label)
    st.markdown(
        f'<div class="here"><i></i>You are here: <b>{current}</b></div>',
        unsafe_allow_html=True,
    )
