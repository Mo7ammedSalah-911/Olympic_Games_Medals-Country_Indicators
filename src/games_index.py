"""Generate the Summer Olympics games index."""

from pathlib import Path

import pandas as pd
import requests

from .config import PROJECT_ROOT, get
from .logging_setup import get_logger


LOGGER = get_logger("games_index")


def _check_url_status(url: str, user_agent: str, delay: float) -> int:
    """Check a Games URL through the scraper's shared robots and pacing logic."""
    from .scrape_medals import _fetch_live

    try:
        _fetch_live(url, user_agent, delay)
    except requests.HTTPError as error:
        if error.response is None:
            raise
        return int(error.response.status_code)
    return 200


def _cache_note(year: int) -> str:
    """Describe the cached page for one Games so an offline rebuild still records its evidence."""
    from .games_dates import cache_file_for

    path = cache_file_for(year)
    return "cached page present" if path.exists() else "cached page missing"


def build_games_index(
    download_status: bool = True,
    output_path: Path | None = None,
) -> pd.DataFrame:
    """Build one row per Summer Games event through 2024.

    ``download_status`` makes live HTTP checks. Without it the index is rebuilt from
    ``config.yaml`` and the cached pages only, so the pipeline runs with ``data/interim`` deleted
    and never touches the network.
    """
    held = list(range(1896, 1917, 4)) + list(range(1920, 1940, 4))
    held += [1948, 1952, 1956, 1960, 1964, 1968, 1972, 1976, 1980, 1984,
             1988, 1992, 1996, 2000, 2004, 2008, 2012, 2016, 2020, 2024]
    rows: list[dict[str, object]] = []
    cancelled = {1916, 1940, 1944}
    for year in sorted(set(held) | cancelled | {1906}):
        status = "intercalated" if year == 1906 else ("cancelled" if year in cancelled else "held")
        held_year = 2021 if year == 2020 else year
        table_url = str(get("scraper", "games_url_template")).format(year=year)
        page_url = str(get("scraper", "games_page_template")).format(year=year)
        if status == "held":
            url = table_url
            note = ""
        else:
            url = page_url
            note = "Games cancelled" if status == "cancelled" else "Intercalated Games"
        if year == 2020:
            note = "Tokyo 2020 Games held in 2021"
        if download_status:
            user_agent = str(get("scraper", "user_agent"))
            delay = float(get("scraper", "delay_seconds"))
            primary_status = _check_url_status(url, user_agent, delay)
            LOGGER.info("Checked %s: HTTP %d", url, primary_status)
            if primary_status != 200:
                fallback_url = page_url if url == table_url else table_url
                fallback_status = _check_url_status(fallback_url, user_agent, delay)
                LOGGER.info("Checked fallback %s: HTTP %d", fallback_url, fallback_status)
                if fallback_status != 200:
                    raise RuntimeError(
                        f"Both Games URLs failed for {year}: "
                        f"HTTP {primary_status} ({url}), HTTP {fallback_status} ({fallback_url})"
                    )
                url = fallback_url
                note = f"{note}; " if note else ""
                note += (
                    f"HTTP {primary_status} at primary URL; HTTP {fallback_status} at fallback URL"
                )
                if url == page_url:
                    note += "; table inside main page"
            else:
                note = f"{note}; " if note else ""
                note += f"HTTP {primary_status}"
        else:
            cache_note = _cache_note(year)
            note = f"{note}; " if note else ""
            note += cache_note
        games_name = f"{held_year if held_year != year else year} Summer Olympics"
        start = get("scope", "games_range").get("start")
        end = get("scope", "games_range").get("end")
        include = status == "held" and (start is None or year >= int(start)) and (end is None or year <= int(end))
        rows.append({
            "games_year": year,
            "held_year": held_year,
            "games_name": games_name,
            "url": url,
            "status": status,
            "include_in_scope": include,
            "notes": note,
        })
    frame = pd.DataFrame(rows, columns=[
        "games_year", "held_year", "games_name", "url", "status", "include_in_scope", "notes"
    ])
    output = output_path or PROJECT_ROOT / str(get("paths", "interim")) / "games_index.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False, encoding="utf-8")
    LOGGER.info("Wrote games index: %s rows", len(frame))
    return frame


def prepare_games_index(
    offline: bool = False,
    download: bool = False,
    sample_n: int | None = None,
) -> pd.DataFrame:
    """Reuse the saved index offline or rebuild it after shared live URL checks."""
    production_path = PROJECT_ROOT / str(get("paths", "interim")) / "games_index.csv"
    output_path = production_path
    if sample_n is not None:
        output_path = production_path.parent / "sample" / production_path.name
    if download:
        return build_games_index(download_status=True, output_path=output_path)
    # Offline is the default: rebuild the index from config.yaml and the cached pages so a run
    # after deleting data/interim produces the same table without any HTTP request.
    return build_games_index(download_status=False, output_path=output_path)


if __name__ == "__main__":
    build_games_index()
