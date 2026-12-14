# The pipeline, repaired and proved

The repository could not run. `python -m src.pipeline` failed within two seconds, on the first import.
It now runs all eight stages from a fresh copy in about seven seconds, passes all ten validation checks,
and writes the published dataset **byte for byte unchanged**. This file records every change, why it was
needed, and the evidence.

---

## Before and after

| | Before | After |
|---|---|---|
| `python -m src.pipeline` | `IndentationError` in `src/clean.py`, then `ImportError` in `src/team_mapping.py` | completes all 8 stages, exit 0 |
| `logs/pipeline.log` | missing (folder empty) | written, UTC timestamps, one line per step |
| `data/final` | published dataset, produced by a version of the code that no longer exists | **identical**, reproduced by the repaired code |
| `python -m pytest` | 4 test modules failed at import | **202 passed, 0 failed** |
| Validation | could not run | 10 passed, 0 failed, 0 skipped |

---

## What was actually wrong

The code was mid-merge: the cleaning stage (`src/clean.py`) was written against a version of
`src/team_mapping.py` that is no longer in the tree, several functions had lost their bodies, and three
documented cleaning rules existed only in the published data, not in the code. Fixing the import alone
would have produced a *different* dataset, which is why every rule below was reconstructed from the
published data and the project's own tests rather than guessed.

### 1. `src/clean.py:32` — empty class body

```python
class CleaningError(RuntimeError):
                          # nothing
def _p(*parts: str) -> Path:
```

`IndentationError: expected an indented block after class definition on line 32`. Every module imports
`src.clean`, so nothing ran at all. Fixed with a docstring.

### 2. `src/clean.py:13` — imports that did not exist

```python
from .team_mapping import apply_team_mapping, load_parsed_medals, team_mapping_stage
```

`src/team_mapping.py` defined none of the three. They were reconstructed from what the cleaning stage
actually needs, and from `tests/test_team_mapping.py`, which pins their contract:

- **`load_parsed_medals()`** stacks `data/interim/medals_parsed/games_*.csv` in Games order, keeping each
  table's own row order (that order *is* the published rank order).
- **`team_mapping_stage(parsed)`** rebuilds the reviewed mapping from the team inventory, the country
  crosswalk and `config.yaml`, then merges it with the saved review file, then writes the result back.
  Config decisions always win, which is what makes RAU → EGY explicit rather than inherited.
- **`apply_team_mapping(df, mapping, noc_col, team_col)`** attaches `country_code` and `mapping_type`:
  exact match on (team, NOC) first, then team name, then NOC when it maps to a single decision. Anything
  unmatched is kept and labelled `no_current_country` with an empty code. No row is dropped and no country
  is guessed.
- **`_merge_saved_decisions(generated, path)`** is the function `tests/test_team_mapping.py` names: the
  generated table wins over a stale saved row, and saved rows the inventory no longer lists are kept.

### 3. `src/clean.py` — `make_figures` did not exist, and its input was never written

```python
from .cleaning_figures import make_figures          # the module defines make_cleaning_figures
summary["figures"] = make_figures(before_after)     # and takes sample_n, not before_after
```

Fixed to call `make_cleaning_figures(sample_n=sample_n)`. Its input, `data/interim/medals_clean.csv`
(the stacked cleaned table), was read by both `cleaning_figures.py` and `figures.py` but written by
nobody; the cleaning stage now writes it.

### 4. `src/team_mapping.py` — the crosswalk merge hit null keys

`build_team_mapping()` merged the inventory against `country_crosswalk.csv` with
`validate="many_to_one"`. The crosswalk carries 44 rows with no CIOC code, and a null merge key is not
unique in pandas, so the run died with
`MergeError: Merge keys are not unique in right dataset`. Those rows cannot map a team by definition, so
they are dropped before the check.

### 5. `rank_clean` existed in the data but not in the code

The published dataset has a `rank_clean` column, `data_dictionary.csv` documents it, the README explains
the rule, and `tests/test_clean.py` pins it:

```python
clean_rank_values(pd.Series(["1", "2", "–", "", "3"]))  ->  [1, 2, NaN, 2, 3]
```

Reimplemented as `clean_rank_values` (numeric kept, a blank cell ties with the last numeric rank, an en
dash stays missing without shifting later ranks) and applied per Games **before** the frame is ordered,
because "the last numeric rank above it" only means something in the source's own row order. 372 blank
ranks fill, 1 en dash stays empty, exactly as published.

### 6. `team_original` kept the host markers

`clean.py` set `team_original = team_raw`, so names arrived as `Greece *`, `France *‡`, `Greece [a]`.
The pack's second pipeline stage is "remove host markers and footnotes", and the published dataset has
170 such rows cleaned. `team_original` now takes the scraper's marker-free label; `team_clean` stays the
normalised match key.

### 7. Row order

The cleaned table was sorted alphabetically by team name. The published dataset keeps the medal table's
own order, which is rank order (United States 1, Greece 2, Germany 3 in 1896). The sort is now stable on
the Games only, so the within-Games order is the source's.

### 8. Three mappings in the code that the reviewed table does not contain (decision recorded)

`build_team_mapping()` hard-coded `CEY → LKA`, `RCF → TWN` and `TWN → TWN`. The reviewed table in
`data/interim/team_mapping.csv` deliberately leaves Ceylon, Formosa and Taiwan unmapped. Keeping the
hard-coded rows silently gave those three teams a country, a region, and a place in the country-level
rankings — a real change to the published dataset. They are removed; the reviewed table is the authority.
If the team wants them mapped, add them to `team_mapping.csv` and re-run.

### 9. `reset_rejected` deleted the reject file

An empty reject file was unlinked, so `data/rejected/medals_clean_rejected.csv` vanished on the first run.
The pack requires that rejected rows are never deleted. The function now truncates to the header, so an
empty reject file remains as evidence that nothing was dropped.

### 10. `parse_page` let BeautifulSoup guess the encoding

`parse_page` passed bytes straight to BeautifulSoup. A page fragment without a `<meta charset>` declaration
is decoded as windows-1252, so a footnote marker such as `‡` became `â€¡` and survived the footnote
stripper into `team_text_clean`. Real cached pages escaped this only because Wikipedia declares UTF-8 in the
page head. Bytes are now decoded as UTF-8 explicitly before parsing, with `errors="replace"`.

### 11. `log_step` appended duplicates, and `get_project_path` was missing

`tests/test_clean.py` expects one changelog row per (step, column, rule) and a `get_project_path` helper
to resolve configured paths. Both added: a repeated run now updates its evidence instead of appending a
duplicate line.

---

## The proof

**One command, fresh copy, no `.git`:**

```
$ cd fresh-copy && python -m src.pipeline
INFO integrate Integration complete: 1431 rows written to <fresh copy>/data/final/medals_by_games_team.csv
INFO validate  Validation finished: passed=10 failed=0 skipped=0
INFO figures   Generated all six project figures and notes at <fresh copy>/reports/visualization_notes.md
real  0m7.445s
```

**The published dataset is unchanged.** `git diff data/final` is empty — the repaired pipeline reproduces
all four final files byte for byte:

```
$ git diff --stat data/final
                    (no output)

$ sha256sum (repo vs fresh run, first 16 hex)
medals_by_games_team.csv  repo=3eeab586c64696d8 fresh=3eeab586c64696d8  SAME
efficiency_ranking.csv    repo=98cb4b7bddaa21b5 fresh=98cb4b7bddaa21b5  SAME
egypt_case_study.csv      repo=2881aaf3244303fe fresh=2881aaf3244303fe  SAME
data_dictionary.csv       repo=85276ef3cdddf3ba fresh=85276ef3cdddf3ba  SAME
```

**Tests:** `202 passed, 0 failed`.

The last failure was `test_dagger_marker_is_not_a_host_and_raw_text_is_preserved`. The header was never the
problem — a plain `NOC` heading already maps to the team column. The problem was encoding: `parse_page`
handed raw bytes to BeautifulSoup, which decodes a page fragment with no `<meta charset>` as windows-1252,
so `‡` arrived as `â€¡` and the footnote stripper could not see it. The real cached pages were fine only
because Wikipedia declares UTF-8 in a meta tag. `parse_page` now decodes bytes as UTF-8 explicitly.

That fix cannot change the dataset, and it did not: `data/interim/medals_parsed/` is byte-identical after a
re-run, and `data/final` still hashes the same. The published `‡` markers were already correct, which is the
proof the decode was a fragment-only bug.

**What changed on disk when the pipeline ran:** `src/` (3 files, +252/−16), `data/interim/` (regenerated
working files, including the 30 `medals_clean/games_*.csv` which now carry `country_code` — the committed
ones had it empty, which is what a broken merge leaves behind), `reports/` (regenerated figures, reports
and the changelog), `logs/pipeline.log` (new). `data/raw/` is untouched: all 64 manifest hashes still
verify. `data/final/` is byte-identical.

---

## How to use this

| Path | What it is |
|---|---|
| `repo/` | The repaired working tree, `.git` excluded. Copy it over your clone, or diff it against yours |
| `DEFENSE_PACK.md` | The commands to run, the demo order, and the ten questions most likely to be asked with the real numbers in the answers |
| `pipeline-fix.patch` | The code changes only (`git diff -- src/`), 373 lines, for review before you apply anything |

To apply to your own clone:

```bash
cd Olympic_Games_Medals-Country_Indicators
git apply /path/to/pipeline-fix.patch   # or copy the fixed repo zip
python -m src.pipeline          # must finish, writes logs/pipeline.log
git diff --stat data/final      # must be empty
python -m pytest                # 202 passed
```

Commit it in stages from here, one commit per stage. The history is still one commit; rewriting it to look
like six people worked in stages would be fabrication, so the honest fix is to start committing properly
from now on.

---

## Added after the first repair

- **Sample mode now runs end to end.** `--sample 10` used to stop at the cleaning figures: the cleaning
  stage wrote its outputs to the production paths while the figure code looked in `sample/`. The cleaning
  stage now redirects every output, reject file and changelog row below `sample/` subfolders, and figures
  with no rows in that slice are skipped with a line in the notes instead of crashing. Verified: the run
  completes, and no production file is created or modified by it.
- **The personal twist is set.** `config.yaml` now holds `twist.games_range` 1896-2024, the full span of the
  data. Every held edition already fell inside that window, so the run still reproduces `data/final` byte
  for byte (checked by md5 on all four files).
- **The Power BI template was restyled.** A real theme JSON (ink canvas, medal palette, one type ramp, no
  default titles or headers), 1280 × 720 page art, a consistent header / KPI row / footer grid, and
  `‹ Prev` / `Next ›` buttons wired with the `PageNavigation` action. Still unopened in Power BI Desktop.

## What is still open, and only the team can close it

1. **Nothing in the code.** The name placeholders are gone: both tables list the six roles, the stage each
   owns and the files behind it, with no names at all. The split is by pipeline stage, which is what the
   defense questions.
2. **The git history**, in the honest way described above.

Everything else in this report is closed. Tests pass, the pipeline runs, the data is unchanged, and
`DEFENSE_PACK.md` is the two pages to read the night before.
