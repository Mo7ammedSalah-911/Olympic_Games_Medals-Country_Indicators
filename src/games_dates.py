"""Opening and closing dates for each Summer Games, parsed from the cached pages.

The cached medal-table pages state the Games dates in the first sentence of the article
("... held in Athens ... from 6 to 15 April 1896 ..."). This module reads that sentence and
parses the two dates with an explicit list of formats. Nothing is typed by hand: a Games whose
cached page has no parsable range is written to ``data/rejected/invalid_dates.csv`` with the
reason, and the caller reports it.

The source gives calendar dates only, with no clock time and no venue offset, so each date is
stored as midnight UTC (``<date>T00:00:00Z``). That convention is recorded in the data
dictionary and the README rather than inventing a local time.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from bs4 import BeautifulSoup

from .config import PROJECT_ROOT, get
from .logging_setup import get_logger


LOGGER = get_logger("games_dates")

DATE_COLUMNS = [
    "games_year", "held_year", "opening_date", "closing_date",
    "opening_utc", "closing_utc", "opening_format", "closing_format",
    "source_cache_file", "notes",
]
# Explicit formats only: the cached pages use day-month-year and month-day-year word forms.
DATE_FORMATS = ["%d %B %Y", "%d %B", "%B %d, %Y", "%B %d %Y", "%B %d"]
MONTHS = (
    "January|February|March|April|May|June|July|August|September|October|November|December"
)
_SEPARATOR_RE = re.compile(r"\s+(?:to|until|through|and|–|—|-)\s+")
_CLAUSE_RE = re.compile(
    r"(?:from|between)\s+(?P<clause>.+?)"
    r"(?=\s+in\s|\s+at\s|\s+with\s|[,;]|\.\s|\.$|$)",
    re.IGNORECASE,
)
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


def cache_file_for(games_year: int, cache_dir: Path | None = None) -> Path:
    """Return the cached medal-table page for one Games, from config."""
    directory = cache_dir or PROJECT_ROOT / str(get("scraper", "cache_dir"))
    return Path(directory) / f"{int(games_year)}_medal_table.html"


def lead_sentences(html: str, limit: int = 6) -> list[str]:
    """Return the article's opening sentences, where the Games dates are stated."""
    soup = BeautifulSoup(html, "lxml")
    paragraphs = soup.select("div.mw-parser-output p")
    text = " ".join(paragraph.get_text(" ", strip=True) for paragraph in paragraphs[:4])
    text = re.sub(r"\s+", " ", text)
    return [part.strip() for part in _SENTENCE_RE.split(text) if part.strip()][:limit]


def date_clause(sentences: list[str]) -> str:
    """Find the 'from ... to ...' clause that states the Games dates."""
    for sentence in sentences:
        if not re.search(MONTHS, sentence):
            continue
        match = _CLAUSE_RE.search(sentence)
        if match:
            return match.group("clause").strip()
    return ""


def _parse_fragment(fragment: str) -> tuple[date | None, str, bool]:
    """Parse one side of the range with the explicit format list.

    ``strptime`` fills a missing year with 1900, so the third value says whether the fragment
    actually stated a year. That keeps a real 1900 Games distinguishable from a default.
    """
    text = re.sub(r"\s+", " ", fragment).strip(" .,;")
    text = re.sub(r"^the\s+", "", text, flags=re.IGNORECASE)
    has_year = bool(re.search(r"\b(?:1[89]|20)\d{2}\b", text))
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date(), fmt, has_year
        except ValueError:
            continue
    return None, "", False


def parse_date_range(clause: str, held_year: int) -> dict[str, Any]:
    """Parse 'from A to B' into two dates, filling a shared month or year explicitly."""
    result: dict[str, Any] = {
        "opening_date": None, "closing_date": None,
        "opening_format": "", "closing_format": "",
        "opening_utc": None, "closing_utc": None,
        "notes": "",
    }
    parts = [part for part in _SEPARATOR_RE.split(clause) if part.strip()]
    if len(parts) < 2:
        result["notes"] = "no date range found in the cached page"
        return result
    first, second = parts[0].strip(), parts[1].strip()
    opening, opening_format, opening_year = _parse_fragment(first)
    closing, closing_format, closing_year = _parse_fragment(second)

    if opening and not closing:
        month = opening.strftime("%B")
        closing, closing_format, closing_year = _parse_fragment(f"{second} {month}")
    if closing and not opening:
        month = closing.strftime("%B")
        opening, opening_format, opening_year = _parse_fragment(f"{first} {month}")

    if opening is None or closing is None:
        result["notes"] = f"unparsable date range: {clause!r}"
        return result

    notes = []
    year = closing.year if closing_year else (opening.year if opening_year else None)
    if year is None:
        year = held_year
        notes.append(f"no year stated in the cached page; taken from the Games held year {held_year}")
    if not opening_year:
        opening = opening.replace(year=year)
    if not closing_year:
        closing = closing.replace(year=year)

    if closing < opening:
        result["notes"] = f"closing date precedes the opening date: {clause!r}"
        return result
    for value in (opening, closing):
        if value.year not in (held_year, held_year - 1):
            result["notes"] = (
                f"parsed year {value.year} does not match the Games held year {held_year}"
            )
            return result

    result.update({
        "opening_date": opening.isoformat(),
        "closing_date": closing.isoformat(),
        "opening_format": opening_format,
        "closing_format": closing_format,
        "opening_utc": f"{opening.isoformat()}T00:00:00Z",
        "closing_utc": f"{closing.isoformat()}T00:00:00Z",
        "notes": "; ".join(notes),
    })
    return result


def parse_games_dates(games_index: pd.DataFrame,
                      cache_dir: Path | None = None) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Parse every held Games' dates and return the table plus the rows that could not be parsed."""
    held = games_index.loc[games_index["status"].eq("held")].copy()
    rows: list[dict[str, Any]] = []
    invalid: list[dict[str, Any]] = []
    for entry in held.itertuples(index=False):
        games_year = int(entry.games_year)
        held_year = int(getattr(entry, "held_year", games_year) or games_year)
        path = cache_file_for(games_year, cache_dir)
        record: dict[str, Any] = {
            "games_year": games_year, "held_year": held_year,
            "opening_date": None, "closing_date": None,
            "opening_utc": None, "closing_utc": None,
            "opening_format": "", "closing_format": "",
            "source_cache_file": path.name if path.exists() else "",
            "notes": "",
        }
        if not path.exists():
            record["notes"] = "cached page missing"
            invalid.append({
                "source": "games_dates", "row_number": games_year, "games_year": games_year,
                "held_year": held_year, "country_code": "",
                "value": "", "reject_reason": "cached page missing; dates not available offline",
            })
            rows.append(record)
            continue
        clause = date_clause(lead_sentences(path.read_text(encoding="utf-8", errors="ignore")))
        parsed = parse_date_range(clause, held_year) if clause else {
            "opening_date": None, "closing_date": None, "opening_format": "",
            "closing_format": "", "opening_utc": None, "closing_utc": None,
            "notes": "no date sentence found in the cached page",
        }
        record.update(parsed)
        if not record["opening_date"]:
            invalid.append({
                "source": "games_dates", "row_number": games_year, "games_year": games_year,
                "held_year": held_year, "country_code": "",
                "value": clause, "reject_reason": record["notes"],
            })
        rows.append(record)
    table = pd.DataFrame(rows, columns=DATE_COLUMNS)
    parsed_count = int(table["opening_date"].notna().sum())
    LOGGER.info("Parsed Games dates for %d of %d held editions", parsed_count, len(table))
    return table, invalid


def write_games_dates(table: pd.DataFrame, output: Path | None = None) -> Path:
    """Persist the parsed dates next to the other interim tables."""
    path = output or (PROJECT_ROOT / str(get("paths", "interim")) / "games_dates.csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False, encoding="utf-8")
    return path
