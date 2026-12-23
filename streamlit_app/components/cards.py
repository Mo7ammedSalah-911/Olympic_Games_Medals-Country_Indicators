"""KPI cards with count-up numbers.

This is the one place where CSS and Plotly cannot do the job: the number has to
grow from zero once the card is on screen. The markup, CSS and script live in
``assets/kpi_cards.html``; the count-up falls back to the final number when the
reader asks for reduced motion.
"""

from __future__ import annotations

import html
import json
import uuid

import streamlit as st

from data import ASSETS_DIR


def _card(markup: dict) -> str:
    label = html.escape(str(markup["label"]))
    note = html.escape(str(markup.get("note", "")))
    tone = " gold" if markup.get("tone") == "gold" else ""
    value = markup.get("value")
    if value is None:
        return (
            f'<div class="kpi-card{tone}">'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">No data</div>'
            f'<div class="kpi-note">{note}</div>'
            "</div>"
        )
    decimals = int(markup.get("decimals", 0))
    group = "1" if markup.get("group", True) else "0"
    prefix = html.escape(str(markup.get("prefix", "")))
    suffix = html.escape(str(markup.get("suffix", "")))
    return (
        f'<div class="kpi-card{tone}">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value" data-target="{float(value)}" data-decimals="{decimals}" '
        f'data-group="{group}" data-prefix="{prefix}" data-suffix="{suffix}">0</div>'
        f'<div class="kpi-note">{note}</div>'
        "</div>"
    )


def kpi_cards(cards: list[dict]) -> None:
    """Render a row of glowing KPI cards whose numbers count up once."""
    template = (ASSETS_DIR / "kpi_cards.html").read_text(encoding="utf-8")
    token = uuid.uuid4().hex[:12]
    markup = "".join(_card(card) for card in cards)
    document = template.replace("__TOKEN__", token).replace("__CARDS__", markup)
    st.html(document, unsafe_allow_javascript=True)


def card_payload(cards: list[dict]) -> str:
    """JSON copy of the card data, handy for tests and debugging."""
    return json.dumps(cards, default=str)
