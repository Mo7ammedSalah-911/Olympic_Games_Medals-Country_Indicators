# data/interim/_archive/

Duplicate and throwaway files moved out of `data/interim/` so the folder shows only what the pipeline
reads. Nothing here is deleted, and nothing here is referenced by `src/`, `scripts/` or `tests/`.

| File | What it is | Why it is here |
|---|---|---|
| `team_mapping (1).csv` | A second copy of `team_mapping.csv`, same columns | The bracketed duplicate a second download leaves behind |
| `fuzzy_review (1).csv` | A second copy of the fuzzy-match review sheet | Same |
| `test_output.csv` | Output of a one-off test run | Not part of any stage |
| `medals_cleaned/` | A full copy of the per-Games cleaned tables | `src/` reads `medals_clean/`, never `medals_cleaned/`; the folder was a renamed duplicate |

Kept rather than deleted because the pack's rule is that nothing is thrown away silently.
