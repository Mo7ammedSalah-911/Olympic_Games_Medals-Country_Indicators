# screenshots/

Real captures of the running pages, taken with headless Chrome at 1600 px wide and 2x pixel density, so
the axis labels, tooltip text and table numbers stay readable when the image is scaled in a README.

| File | Page | Size |
|---|---|---|
| `page-overview.png` | Dashboard, page 01 Overview | 1600 x 1157 @2x |
| `page-nations.png` | Dashboard, page 02 Nations | 1600 x 1379 @2x |
| `page-efficiency.png` | Dashboard, page 03 Efficiency | 1600 x 1284 @2x |
| `page-egypt.png` | Dashboard, page 04 Egypt | 1600 x 1157 @2x |
| `page-hosts.png` | Dashboard, page 05 Hosts | 1600 x 1816 @2x |
| `page-quality.png` | Dashboard, page 06 Data quality | 1600 x 1643 @2x |
| `landing-hero.png` | Landing page, hero at 1600 x 900 | 1600 x 900 @2x |
| `landing-full.png` | Landing page, whole page | 1600 x 3553 @2x |

The dashboard pages were captured with `?page=<id>&shot=1`, which renders the page in its final state with
transitions off, so the screenshot shows the same thing every time. `gifs/` holds the moving versions.

## What these are not

They are not screenshots of Power BI. Power BI Desktop cannot run in the environment where this package was
built, so no image here pretends to be one. The Power BI report has the same six pages, the same measures
and the same numbers; open `../powerbi/Olympic_Games_Dashboard.pbit` to see it.
