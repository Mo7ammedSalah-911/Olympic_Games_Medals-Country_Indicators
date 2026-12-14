# screenshots/gifs/

Animated GIFs recorded from the running pages, frame by frame, at 5 frames per second.

| File | What moves in it | Frames |
|---|---|---|
| `page-overview.gif` | Page 01 entrance: the header slides in, KPI numbers count up, the stacked columns grow bar by bar, the region and all-time bars extend, the table and insight strips fade in | 14 |
| `page-nations.gif` | Page 02: the six-team line is drawn left to right, then the Africa region filter is clicked and the leaderboard redraws | 17 |
| `page-efficiency.gif` | Page 03: the scatter dots fade in, then the Games-year selector is set to 1988 and both rankings redraw | 17 |
| `page-egypt.gif` | Page 04: counters run up to 41 medals, 12 Games, 6 best, and the Games-by-Games columns grow | 11 |
| `page-hosts.gif` | Page 05: the host columns and the host-bump bars extend, counters run | 11 |
| `page-quality.gif` | Page 06: coverage columns and missing-value bars build, counters run to 1,431 rows and 10/10 checks | 11 |
| `landing-hero.gif` | The landing hero: Olympic rings drawn stroke by stroke, the floating stat cards arriving, the medal bar filling, the counters running | 12 |
| `olympic-pipeline.gif` | **The team's own pipeline animation**, not captured by this build: it is `Documents/olympic_pipelineFV.gif` from the repository, copied here unmodified so the README can show it | 201 |

Both were captured with headless Chrome from the real pages with JavaScript and animation on, then encoded
with ffmpeg (palette generation, 128 colours, Bayer dithering) to keep the files small enough for a README.
The static frames in `../` are the end state of the same pages.
