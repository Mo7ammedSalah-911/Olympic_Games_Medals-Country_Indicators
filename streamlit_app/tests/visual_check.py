"""Headless browser check: open every page, screenshot it, and collect console errors.

Usage (from the streamlit_app directory, with the app not already running)::

    python tests/visual_check.py --width 1440 --height 900 --out /tmp/shots/desktop
    python tests/visual_check.py --width 390 --height 844 --out /tmp/shots/phone

The script starts Streamlit on a spare port, walks the sidebar navigation the way
a reader would, saves one screenshot per page and exits non-zero if a page raises
or the browser reports a real error.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

APP_DIR = Path(__file__).resolve().parents[1]
PORT = 8599
BASE = f"http://localhost:{PORT}"
NAV_LINK = 'a[data-testid="stSidebarNavLink"]'
COLLAPSE = '[data-testid="stSidebarCollapsedControl"] button'


def wait_for_server(timeout: float = 90.0) -> None:
    """Block until Streamlit answers its health endpoint."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE}/_stcore/health", timeout=2) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, ConnectionError, OSError):
            time.sleep(0.6)
    raise RuntimeError("Streamlit did not start in time")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--width", type=int, default=1440)
    parser.add_argument("--height", type=int, default=900)
    parser.add_argument("--out", type=Path, default=Path("/tmp/shots"))
    parser.add_argument("--wait", type=float, default=3.0)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    narrow = args.width < 760

    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.port",
            str(PORT),
            "--server.headless",
            "true",
            "--server.fileWatcherType",
            "none",
            "--browser.gatherUsageStats",
            "false",
        ],
        cwd=APP_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    problems: list[str] = []
    saved: list[str] = []
    try:
        wait_for_server()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": args.width, "height": args.height})
            console_errors: list[str] = []
            bad_responses: list[str] = []
            page.on(
                "console",
                lambda message: console_errors.append(message.text)
                if message.type == "error"
                else None,
            )
            page.on("pageerror", lambda error: console_errors.append(f"pageerror: {error}"))
            page.on(
                "response",
                lambda response: bad_responses.append(f"{response.status} {response.url}")
                if response.status >= 400
                else None,
            )

            page.goto(BASE, wait_until="networkidle")
            page.wait_for_selector('[data-testid="stAppViewContainer"]', timeout=60000)
            time.sleep(args.wait)

            links = page.locator(NAV_LINK)
            count = links.count()
            if count == 0:
                problems.append("no sidebar navigation links found")
            for index in range(count):
                console_errors.clear()
                bad_responses.clear()
                if narrow and not page.locator('[data-testid="stSidebar"]').is_visible():
                    try:
                        page.click(COLLAPSE, timeout=3000)
                        time.sleep(0.5)
                    except Exception:  # noqa: BLE001 - the sidebar may already be open
                        pass
                label = page.locator(NAV_LINK).nth(index).inner_text().strip()
                page.locator(NAV_LINK).nth(index).click()
                page.wait_for_load_state("networkidle")
                time.sleep(args.wait)
                if narrow:
                    # Hide the overlay sidebar so the phone screenshot shows the page itself.
                    page.add_style_tag(content='[data-testid="stSidebar"]{display:none !important}')
                    time.sleep(0.4)
                name = f"{index + 1:02d}_{label.lower().replace(' ', '_')}_{args.width}.png"
                shot = args.out / name
                page.screenshot(path=str(shot))
                saved.append(str(shot))
                if page.query_selector('[data-testid="stException"]'):
                    problems.append(f"{label}: page raised an exception")
                real_errors = [error for error in console_errors if "favicon" not in error.lower()]
                if real_errors:
                    problems.append(f"{label}: console errors {real_errors[:3]}")
                real_bad = [
                    item
                    for item in bad_responses
                    if "_stcore/health" not in item and "_stcore/host-config" not in item
                ]
                if real_bad:
                    problems.append(f"{label}: failed requests {real_bad[:3]}")
                print(f"saved {shot}")
            browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()

    if problems:
        print("PROBLEMS:")
        for problem in problems:
            print(" -", problem)
        return 1
    print(f"no problems found across {len(saved)} pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
