"""The ambience control: a local CC0 crowd loop that never starts on its own.

The audio file and its licence are recorded in the README. Nothing here autoplays:
the reader has to press the button, and the track is muted until they do.
"""

from __future__ import annotations

import uuid

import streamlit as st

from data import ASSETS_DIR


def ambience() -> None:
    """Render the discreet play/pause control for the local crowd loop."""
    template = (ASSETS_DIR / "audio_player.html").read_text(encoding="utf-8")
    st.html(template.replace("__TOKEN__", uuid.uuid4().hex[:12]), unsafe_allow_javascript=True)
