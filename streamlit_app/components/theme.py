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
BG = "#0A0E17"
BG_DEEP = "#060911"
CARD = "#121722"
CARD_2 = "#1A2130"

# --- Type -------------------------------------------------------------------
TEXT = "#F2F5FA"
MUTED = "#9BA5B8"

# --- Meaning ----------------------------------------------------------------
ACCENT = "#4C8DFF"
ACCENT_LIGHT = "#A9C6FF"
ACCENT_DEEP = "#1D3F7C"  # the low end of the blue ramps
ACCENT_STRONG = "#5C99FF"
ACCENT_STRONG_2 = "#2F63D6"
ON_ACCENT = "#FFFFFF"
SECONDARY = "#C2C9D4"
GOLD = "#F3C24B"
BRONZE = "#C77A45"

# --- Lines ------------------------------------------------------------------
BORDER = "rgba(255, 255, 255, 0.09)"
BORDER_STRONG = "rgba(255, 255, 255, 0.17)"
GRID = "rgba(255, 255, 255, 0.06)"
AXIS_LINE = "rgba(255, 255, 255, 0.14)"

# --- Families ---------------------------------------------------------------
FONT_UI = '"Inter", "Noto Sans Arabic", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
FONT_DISPLAY = '"Playfair Display", "Iowan Old Style", Georgia, serif'

# --- Series -----------------------------------------------------------------
# A restrained ramp: accent, its light tint, silver, bronze, gold. Enough for
# five compared countries without turning the page into a paint chart.
CATEGORICAL = [ACCENT, "#37C2B2", "#9B8CFF", GOLD, "#E8735A"]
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
    "Inter": "inter-latin-var.woff2",
    "Playfair Display": "playfair-display-600.woff2",
    "Noto Sans Arabic": "noto-sans-arabic-arabic-var.woff2",
}
