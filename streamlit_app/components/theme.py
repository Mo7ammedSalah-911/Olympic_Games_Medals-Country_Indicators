"""The single source of truth for the dashboard's look.

`assets/style.css` declares the same values as CSS custom properties, the Plotly
template below feeds every chart, and the KPI card markup reads the same names.
`tests/test_theme.py` parses the stylesheet and fails if the two drift apart, so
a chart can never be drawn in a colour the page does not use.

Palette follows the project brief: one accent (blue) for interaction and totals,
one secondary (silver) for neutral series, gold reserved for meaning (gold
medals, highlights, the hero eyebrow), bronze for bronze medals and negative
residuals. Nothing decorative uses gold.
"""

from __future__ import annotations

# --- Surfaces ---------------------------------------------------------------
BG = "#0C1A17"
BG_DEEP = "#07110F"
CARD = "#12251F"
CARD_2 = "#1A332B"

# --- Type -------------------------------------------------------------------
TEXT = "#F4F1E6"
MUTED = "#9DB5AA"

# --- Meaning ----------------------------------------------------------------
ACCENT = "#2FBF8A"
ACCENT_LIGHT = "#A8E6CD"
ACCENT_DEEP = "#145A43"  # the low end of the blue ramps
ACCENT_STRONG = "#45D39E"
ACCENT_STRONG_2 = "#1E9A6E"
ON_ACCENT = "#04140E"
SECONDARY = "#CBD3D6"
GOLD = "#E9B949"
BRONZE = "#C9804F"

# --- Lines ------------------------------------------------------------------
BORDER = "rgba(255, 255, 255, 0.09)"
BORDER_STRONG = "rgba(255, 255, 255, 0.17)"
GRID = "rgba(255, 255, 255, 0.06)"
AXIS_LINE = "rgba(255, 255, 255, 0.14)"

# --- Families ---------------------------------------------------------------
FONT_UI = '"Cairo", "Noto Sans Arabic", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
FONT_DISPLAY = '"Marcellus", "Iowan Old Style", Georgia, serif'

# --- Series -----------------------------------------------------------------
# A restrained ramp: accent, its light tint, silver, bronze, gold. Enough for
# five compared countries without turning the page into a paint chart.
CATEGORICAL = [ACCENT, "#5AB4E5", "#B79CFF", GOLD, "#F0765F"]
MEDAL_COLORS = {"gold": GOLD, "silver": SECONDARY, "bronze": BRONZE, "total_calc": ACCENT}

# The custom properties written in assets/style.css, as (name, value). The test
# compares these with the stylesheet so CSS and charts cannot disagree.
CSS_TOKENS = {
    "--bg": BG,
    "--bg-deep": BG_DEEP,
    "--card": CARD,
    "--card-2": CARD_2,
    "--text": TEXT,
    "--muted": MUTED,
    "--accent": ACCENT,
    "--accent-light": ACCENT_LIGHT,
    "--accent-deep": ACCENT_DEEP,
    "--accent-strong": ACCENT_STRONG,
    "--accent-strong-2": ACCENT_STRONG_2,
    "--on-accent": ON_ACCENT,
    "--secondary": SECONDARY,
    "--gold": GOLD,
    "--bronze": BRONZE,
    "--hairline": "rgba(255, 255, 255, 0.09)",
    "--hairline-strong": "rgba(255, 255, 255, 0.17)",
    "--r-card": "12px",
    "--r-control": "8px",
}

# Local webfonts, served from /app/static/fonts/ (server.enableStaticServing).
FONT_FILES = {
    "Cairo": "cairo-latin-var.woff2",
    "Marcellus": "marcellus-400.woff2",
    "Noto Sans Arabic": "noto-sans-arabic-arabic-var.woff2",
}


# --- Runtime theme switch ---------------------------------------------------
# app.py rebuilds the components package on every run, so this is re-evaluated
# each time and the charts pick up the palette the reader chose.
import re as _re

import streamlit as _st

hexm={"0C1A17":"F6F4FD","07110F":"ECE8FA","12251F":"FFFFFF","1A332B":"F1EEFC","F4F1E6":"1E1640","9DB5AA":"625B80",
"2FBF8A":"5B3FD6","A8E6CD":"8C76EA","145A43":"C9BDF7","45D39E":"6D52E3","1E9A6E":"452CB5","04140E":"FFFFFF",
"CBD3D6":"8A93A6","E9B949":"A87400","C9804F":"A85A32","5AB4E5":"0B86B8","B79CFF":"D6377A","F0765F":"D9542B","D5DDD3":"3A3260"}
rgbm={"47,191,138":"91,63,214","233,185,73":"168,116,0","255,255,255":"30,22,64","244,241,230":"30,22,64",
"12,26,23":"246,244,253","18,37,31":"255,255,255","7,17,15":"236,232,250"}


def _light(value):
    if isinstance(value, str):
        value = _re.sub(r"#([0-9A-Fa-f]{6})", lambda m: "#" + hexm.get(m[1].upper(), m[1]), value)

        def swap(m):
            key = f"{m[1]},{m[2]},{m[3]}"
            return "rgba(" + rgbm.get(key, key)

        return _re.sub(r"rgba\(\s*(\d+),\s*(\d+),\s*(\d+)", swap, value)
    if isinstance(value, list):
        return [_light(item) for item in value]
    if isinstance(value, dict):
        return {key: _light(item) for key, item in value.items()}
    return value


if _st.session_state.get("ui_theme") == "light":
    for _name in [n for n in list(globals()) if n.isupper()]:
        globals()[_name] = _light(globals()[_name])
