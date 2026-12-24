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
BG = "#0B1020"
BG_DEEP = "#070B17"
CARD = "#151E33"
CARD_2 = "#1D2A4A"

# --- Type -------------------------------------------------------------------
TEXT = "#F4F6FB"
MUTED = "#9AA4BF"

# --- Meaning ----------------------------------------------------------------
ACCENT = "#3D7BFF"
ACCENT_LIGHT = "#9CC0FF"
ACCENT_DEEP = "#1F3E7A"  # the low end of the blue ramps
ACCENT_STRONG = "#4A8CFF"
ACCENT_STRONG_2 = "#2E63D6"
ON_ACCENT = "#FFFFFF"
SECONDARY = "#C0C7D1"
GOLD = "#FFC93C"
BRONZE = "#D97A45"

# --- Lines ------------------------------------------------------------------
BORDER = "rgba(154, 164, 191, 0.16)"
BORDER_STRONG = "rgba(154, 164, 191, 0.30)"
GRID = "rgba(154, 164, 191, 0.14)"
AXIS_LINE = "rgba(154, 164, 191, 0.30)"

# --- Families ---------------------------------------------------------------
FONT_UI = '"Inter", "Noto Sans Arabic", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
FONT_DISPLAY = '"Playfair Display", "Iowan Old Style", Georgia, serif'

# --- Series -----------------------------------------------------------------
# A restrained ramp: accent, its light tint, silver, bronze, gold. Enough for
# five compared countries without turning the page into a paint chart.
CATEGORICAL = [ACCENT, ACCENT_LIGHT, SECONDARY, BRONZE, GOLD]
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
}

# Local webfonts, served from /app/static/fonts/ (server.enableStaticServing).
FONT_FILES = {
    "Inter": "inter-latin-var.woff2",
    "Playfair Display": "playfair-display-600.woff2",
    "Noto Sans Arabic": "noto-sans-arabic-arabic-var.woff2",
}
