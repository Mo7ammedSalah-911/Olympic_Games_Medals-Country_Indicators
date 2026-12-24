"""The CSS, the Plotly palette and the shipped files must agree.

Run with: pytest streamlit_app/tests -q
"""

from __future__ import annotations

import re
from pathlib import Path

import components.charts as charts
import components.theme as theme

APP_DIR = Path(__file__).resolve().parents[1]
CSS = (APP_DIR / "assets" / "style.css").read_text(encoding="utf-8")
KPI_HTML = (APP_DIR / "assets" / "kpi_cards.html").read_text(encoding="utf-8")
AUDIO_HTML = (APP_DIR / "assets" / "audio_player.html").read_text(encoding="utf-8")


def css_tokens() -> dict[str, str]:
    """Parse the :root block of the stylesheet into a name -> value dict."""
    root = re.search(r":root\s*\{(.*?)\}", CSS, re.S)
    assert root, "style.css has no :root block"
    tokens = {}
    for name, value in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", root.group(1)):
        tokens[name.strip()] = value.strip()
    return tokens


def test_css_tokens_match_theme_module() -> None:
    tokens = css_tokens()
    for name, value in theme.CSS_TOKENS.items():
        assert name in tokens, f"{name} missing from style.css"
        assert tokens[name].lower() == value.lower(), f"{name} differs: {tokens[name]} vs {value}"


def test_chart_palette_comes_from_the_theme() -> None:
    assert charts.ACCENT == theme.ACCENT
    assert charts.GOLD == theme.GOLD
    assert charts.MUTED == theme.MUTED
    assert charts.CARD == theme.CARD
    assert charts.CATEGORICAL == theme.CATEGORICAL
    assert charts.MEDAL_COLORS == theme.MEDAL_COLORS
    assert charts.SILVER == theme.SECONDARY


def test_every_chart_colour_is_declared_in_the_stylesheet() -> None:
    """A hex used by a chart must also be a page colour, or the two disagree."""
    declared = {value.lower() for value in css_tokens().values()}
    declared |= {colour.lower() for colour in theme.CATEGORICAL}
    declared |= {theme.BG_DEEP.lower(), theme.CARD_2.lower(), theme.ACCENT_LIGHT.lower(),
                 theme.ACCENT_DEEP.lower()}
    source = (APP_DIR / "components" / "charts.py").read_text(encoding="utf-8")
    hexes = {match.lower() for match in re.findall(r'"#([0-9A-Fa-f]{6})"', source)}
    stray = sorted(hexes - declared)
    assert not stray, f"chart colours not in the palette: {stray}"


def test_fonts_are_local_and_shipped() -> None:
    for family, filename in theme.FONT_FILES.items():
        path = APP_DIR / "static" / "fonts" / filename
        assert path.is_file(), f"{filename} is not shipped"
        assert path.stat().st_size > 1000
        assert f"/app/static/fonts/{filename}" in CSS, f"{filename} not declared in style.css"
        assert family in CSS


def test_no_remote_assets_in_the_theme_layer() -> None:
    """The app works offline: no CDN, no remote fonts, no remote images."""
    for name, text in (("style.css", CSS), ("kpi_cards.html", KPI_HTML), ("audio_player.html", AUDIO_HTML)):
        remote = re.findall(r"url\(\s*['\"]?https?://", text)
        assert not remote, f"{name} loads a remote asset"


def test_components_use_the_palette_variables() -> None:
    for name, text in (("kpi_cards.html", KPI_HTML), ("audio_player.html", AUDIO_HTML)):
        assert "var(--" in text, f"{name} does not use the shared tokens"
        stray = re.findall(r"#[0-9a-fA-F]{6}", text)
        assert not stray, f"{name} hardcodes colours: {stray}"


def test_music_file_is_the_one_the_player_loads() -> None:
    assert "/app/static/music.mp3" in AUDIO_HTML
    music = APP_DIR / "static" / "music.mp3"
    assert music.is_file() and music.stat().st_size > 200_000
    assert "music.mp3" in (APP_DIR / "README.md").read_text(encoding="utf-8")


def test_reduced_motion_rules_exist() -> None:
    assert "prefers-reduced-motion: reduce" in CSS
    assert "prefers-reduced-motion: no-preference" in CSS
    assert "animation: none !important" in CSS
