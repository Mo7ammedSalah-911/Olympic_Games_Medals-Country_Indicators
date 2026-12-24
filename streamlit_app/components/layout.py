"""Page chrome: header, findings, notes, empty states and the CSS layer."""

from __future__ import annotations

import html

import streamlit as st

from data import ASSETS_DIR


def inject_css() -> None:
    """Load assets/style.css into the page as one <style> block.

    Read and inject the text rather than handing st.html a path: with the path
    form the rules did not reach the page's cascade (measured: the page fell
    back to the default UI font and none of these rules applied).
    """
    name = "style_light.css" if st.session_state.get("ui_theme") == "light" else "style.css"
    css = (ASSETS_DIR / name).read_text(encoding="utf-8")
    st.html(f"<style>{css}</style>")


def page_header(eyebrow: str, title: str, subtitle: str, hero: bool = True) -> None:
    """Consistent page header. Every page sits on the stadium photo band.

    The photo is handed to the stylesheet as --hero-image and the stylesheet
    builds the scrim on top of it: the gradient fades into the page ground, so
    the band has no bottom edge and never reads as a plate behind the text.
    """
    style = ' style="--hero-image:url(./app/static/panathenaic-stadium.webp)"' if hero else ""
    st.markdown(
        f'<div class="page-header{" hero" if hero else ""}"{style}>'
        f'<div class="hero-copy"><div class="eyebrow">{html.escape(eyebrow)}</div>'
        f"<h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p></div></div>",
        unsafe_allow_html=True,
    )


def finding(text: str) -> None:
    """The one-or-two sentence finding shown under a required chart."""
    st.markdown(
        f'<div class="finding"><span class="finding-label">Finding</span>'
        f"&#32;<span>{html.escape(text)}</span></div>",
        unsafe_allow_html=True,
    )


def note(text: str) -> None:
    """Small muted note under a chart: exclusions, units, caveats."""
    st.markdown(f'<div class="note">{html.escape(text)}</div>', unsafe_allow_html=True)


def empty_state(text: str) -> None:
    """Shown instead of a chart when the filters return nothing."""
    st.markdown(f'<div class="empty-state">{html.escape(text)}</div>', unsafe_allow_html=True)


def section(title: str) -> None:
    """Section heading between blocks of a page."""
    st.markdown(f'<div class="section-title">{html.escape(title)}</div>', unsafe_allow_html=True)


def chip(text: str, muted: bool = False) -> str:
    """One small pill describing an active filter."""
    tone = " muted" if muted else ""
    return f'<span class="filter-chip{tone}">{html.escape(text)}</span>'

