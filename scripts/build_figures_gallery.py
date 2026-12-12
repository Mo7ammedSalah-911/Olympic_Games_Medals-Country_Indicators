"""Embed available pipeline PNGs into one offline HTML gallery."""

import base64
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import PROJECT_ROOT


FIGURES = [
    ("Figure 1", "figure_1_missingness_before_after.png"),
    ("Figure 2", "figure_2_population_before_after.png"),
    ("Figure 3", "figure_3_merge_counts.png"),
    ("Figure 4", "figure_4_egypt_medals.png"),
    ("Figure 5", "figure_5_medals_vs_gdp.png"),
    ("Figure 6", "figure_6_top15_medals_per_million.png"),
]


def _read_notes(path: Path) -> dict[str, str]:
    """Extract generated figure findings so the gallery never maintains duplicate prose."""
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    sections = re.findall(r"^## (Figure \d+:[^\n]+)\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return {
        title.split(":", 1)[0]: " ".join(line.strip() for line in body.splitlines() if line.strip())
        for title, body in sections
    }


def main() -> Path:
    """Write the gallery only when all six real figures and notes are available."""
    figures = PROJECT_ROOT / "reports/figures"
    notes = _read_notes(PROJECT_ROOT / "reports/visualization_notes.md")
    missing_notes = [title for title, _ in FIGURES if title not in notes]
    if missing_notes:
        raise ValueError(f"Visualization notes are missing for: {', '.join(missing_notes)}")
    cards = []
    for title, filename in FIGURES:
        path = figures / filename
        if not path.is_file() or path.stat().st_size == 0:
            raise FileNotFoundError(f"Required figure is missing or empty: {path}")
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        image = f'<img src="data:image/png;base64,{encoded}" alt="{title}">'
        note = html.escape(notes.get(title, "Pipeline finding is pending the required source data."))
        cards.append(f'<section><h2>{title}</h2>{image}<p>{note}</p></section>')
    document = (
        "<!doctype html><html><head><meta charset=\"utf-8\">"
        "<title>Project 7 Figures</title>"
        "<style>body{font-family:Arial;margin:24px}section{border:1px solid #ccc;"
        "margin:16px 0;padding:16px}img{max-width:100%;height:auto}"
        ".missing{padding:40px;background:#f4f4f4}</style></head>"
        "<body><h1>Project 7 Olympic Data Figures</h1>"
        + "".join(cards)
        + "</body></html>"
    )
    output = PROJECT_ROOT / "reports/figures_gallery.html"
    output.write_text(document, encoding="utf-8")
    print(output)
    return output


if __name__ == "__main__":
    main()
