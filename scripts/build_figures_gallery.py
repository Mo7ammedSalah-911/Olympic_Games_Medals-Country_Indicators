"""Embed available pipeline PNGs into one offline HTML gallery."""

import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import PROJECT_ROOT


FIGURES = [
    ("Figure 1", "figure_4_egypt_medals.png", "Egypt medal history; pending the integrated Egypt case study."),
    ("Figure 2", "figure_5_medals_vs_gdp.png", "Medals versus GDP; pending integrated data and real country metadata."),
    ("Figure 3", "figure_6_top15_medals_per_million.png", "Top countries by medals per million; pending the ranking."),
    ("Figure 4", "figure_1_missingness_before_after.png", "Missing values before and after cleaning."),
    ("Figure 5", "figure_2_population_before_after.png", "Population before and after removing World Bank aggregates."),
    ("Figure 6", "figure_3_merge_counts.png", "Main merge outcomes; pending the merge log."),
]


def main() -> Path:
    """Write an offline HTML page with real PNGs where available."""
    figures = PROJECT_ROOT / "reports/figures"
    cards = []
    for title, filename, note in FIGURES:
        path = figures / filename
        if path.exists() and path.stat().st_size > 0:
            encoded = base64.b64encode(path.read_bytes()).decode("ascii")
            image = f'<img src="data:image/png;base64,{encoded}" alt="{title}">'
        else:
            image = '<div class="missing">Plot not yet available because upstream integration data is missing.</div>'
        cards.append(f'<section><h2>{title}</h2>{image}<p>{note}</p></section>')
    html = (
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
    output.write_text(html, encoding="utf-8")
    print(output)
    return output


if __name__ == "__main__":
    main()
