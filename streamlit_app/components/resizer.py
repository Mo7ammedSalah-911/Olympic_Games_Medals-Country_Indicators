"""A draggable edge on the sidebar, so the reader can size it.

Streamlit has no built-in sidebar resize, so this injects one small script: a
grip on the sidebar's right edge that sets the column's width while you drag,
clamps it to a sane range, and remembers the width in localStorage. The width is
re-applied after every rerun, because Streamlit re-renders the sidebar element.
"""

from __future__ import annotations

import streamlit as st

KEY = "olympic-sidebar-width"

SCRIPT = """
<script>
  (function () {
    var KEY = "__KEY__";
    var MIN = 240;
    var MAX = 560;

    function sidebar() {
      return document.querySelector('[data-testid="stSidebar"]');
    }

    function widthOf(el) {
      var box = el.getBoundingClientRect();
      return Math.round(box.width);
    }

    function apply() {
      var el = sidebar();
      if (!el) {
        return;
      }
      var saved = parseInt(window.localStorage.getItem(KEY) || "0", 10);
      if (saved >= MIN && saved <= MAX) {
        el.style.setProperty("width", saved + "px", "important");
        el.style.setProperty("min-width", saved + "px", "important");
        el.style.setProperty("max-width", saved + "px", "important");
      }
      placeGrip(el);
    }

    function placeGrip(el) {
      var grip = document.querySelector(".side-grip");
      if (!grip) {
        grip = document.createElement("div");
        grip.className = "side-grip";
        grip.title = "Drag to resize the filters column";
        document.body.appendChild(grip);
        startDrag(grip);
      }
      var width = widthOf(el);
      grip.style.display = width > 40 ? "block" : "none";
      grip.style.left = Math.max(width, 0) + "px";
    }

    function startDrag(grip) {
      var dragging = false;
      grip.addEventListener("pointerdown", function (event) {
        dragging = true;
        grip.classList.add("dragging");
        document.body.classList.add("side-dragging");
        grip.setPointerCapture(event.pointerId);
        event.preventDefault();
      });
      grip.addEventListener("pointermove", function (event) {
        if (!dragging) {
          return;
        }
        var el = sidebar();
        if (!el) {
          return;
        }
        var width = Math.min(MAX, Math.max(MIN, Math.round(event.clientX)));
        el.style.setProperty("width", width + "px", "important");
        el.style.setProperty("min-width", width + "px", "important");
        el.style.setProperty("max-width", width + "px", "important");
        grip.style.left = width + "px";
      });
      function stop(event) {
        if (!dragging) {
          return;
        }
        dragging = false;
        grip.classList.remove("dragging");
        document.body.classList.remove("side-dragging");
        var el = sidebar();
        if (el) {
          window.localStorage.setItem(KEY, String(widthOf(el)));
        }
      }
      grip.addEventListener("pointerup", stop);
      grip.addEventListener("pointercancel", stop);
    }

    apply();
    // Streamlit re-renders the sidebar on every rerun and when the page changes;
    // re-applying the stored width is cheaper than a MutationObserver here.
    window.setInterval(apply, 500);
  })();
</script>
"""


def install() -> None:
    """Add the resize grip to the sidebar (call once per rerun)."""
    st.html(SCRIPT.replace("__KEY__", KEY), unsafe_allow_javascript=True)
