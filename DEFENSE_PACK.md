# Defense pack

Short, speakable, and every number comes from `data/final`. Read the first page the night before.

---

## 1. What the instructor will run, and what you should see

From the project root, on a clean copy:

```bash
python -m pip install -r requirements.txt
python -m src.pipeline
python -m pytest
```

Expect, in order:

```
INFO validate  Validation finished: passed=10 failed=0 skipped=0
INFO figures   Generated all six project figures and notes at reports/visualization_notes.md
```

The whole run takes about **7 seconds**. It writes `logs/pipeline.log` (UTC timestamps, one line per step).
Then `pytest` prints **202 passed**.

The three things they check next:

```bash
git diff --stat data/final        # must print nothing: the run reproduces the published dataset
python -c "import hashlib;print(hashlib.sha256(open('data/raw/SP.POP.TOTL.zip','rb').read()).hexdigest())"
# must equal the sha256 column in data/raw/MANIFEST.csv
cat reports/row_counts.csv        # raw = final + rejected, every source, difference 0
```

If they ask for one stage only: `python -m src.pipeline --stage clean` (or `validate`, or `figures`).

**"What was your personal twist?"** — *"The full span of the data: every Games from 1896 to 2024. It is set
in `config.yaml` under `twist.games_range`, and because it covers exactly what the sources contain, the run
reproduces `data/final` byte for byte."* The same answer covers a sample run: `--sample 10` walks every
stage on the first ten Games editions and writes everything under `sample/` folders, so a demo can never
touch the published data.

---

## 2. Demo order

**Open `landing/index.html` first.** Ten seconds, no clicking: the rings draw, the counters run, the six
page cards are the dashboard. Say: *"This is the front door. Six pages, one question each. Every number on
every page comes from the four files in `data/final`."*

Then the dashboard, in this order, one sentence each:

| Page | Say this | Point at |
|---|---|---|
| 01 Overview | "30 Games, 1,431 team rows, 17,915 medals. The record grows because the Games grew: 122 medals to 11 teams in 1896, 1,044 to 92 in Paris." | the stacked columns |
| 02 Nations | "United States 2,783 medals, Soviet Union 1,010, Great Britain 991. The line chart is the same six teams over all 30 Games." | the six-team line |
| 03 Efficiency | "Per person and per dollar the table changes completely: New Zealand leads 2024 with 3.78 medals per million. Log scale because GDP runs from 689 million to 29 trillion." | the scatter |
| 04 Egypt | "Egypt has 41 medals in 12 Games, best Games Tokyo 2020 with 6. The 1960 row is United Arab Republic, mapped to Egypt on purpose." | Egypt's columns |
| 05 Hosts | "A host averages 67.9 medals, everyone else 11.3. That gap is why the table needs a host flag." | the host bump bars |
| 06 Data quality | "73% indicator coverage, 21 teams with no current country kept as their own rows, and the ten checks re-run live from the final table." | the checks table |

Then open `powerbi/Olympic_Games_Dashboard.pbit` only if they ask for Power BI. Point at the page
navigator and the `‹ Prev` / `Next ›` buttons and say: *"Six pages, same measures, same data, on the project's
own theme: ink canvas, gold / silver / bronze, one type ramp, page art, no default Power BI chrome. Power BI
pages don't animate on their own — the animation lives in the HTML dashboard, and inside Power BI the only
true animation is the Play Axis visual, which is one click from AppSource."*

If they ask how the Power BI file was built without a Windows machine: `pbi-tools` Core compiled it from a
source folder (`powerbi/model/Olympic_Dashboard_PBI/`), which is why every page, measure and relationship is
readable as JSON instead of hidden inside a binary. Say that the first open is theirs, because Power BI
Desktop was never available here.

---

## 3. The ten questions most likely to come, with answers

**1. How did you handle the Soviet Union and the Unified Team?**
They stay as their own rows and are never guessed into a modern country. Soviet Union: 9 Games 1952–1988,
1,010 medals, `mapping_type = no_current_country`, `country_code` empty. Unified Team 1992: 112 medals,
same treatment. That is why country-level rankings cover 140 countries, not 166 teams.

**2. Two tables have different layouts. How do they end up with the same columns?**
One extractor per layout — `type1`, `type2`, `type3` — and all three return the same eleven columns. The
`source_layout` column records which one parsed the page, so you can prove it. Everything downstream reads
the same schema.

**3. Why population for the Games year, not the latest year?**
The medals were won by that year's country. Tokyo's Games are labelled 2020 but were held in 2021, which is
why `held_year` exists next to `games_year`. The World Bank series start in 1960, so 13 of the 30 Games have
no denominator at all and appear in medal charts only.

**4. How do you check total = gold + silver + bronze, and what did you find?**
`total_calc` is computed from the three counts and equals it on all 1,431 rows. The source's own total,
`total_raw`, is kept separately and disagrees with `total_calc` on **zero** rows. The check is one of the
ten in `reports/validation_report.md`, and the dashboard re-runs all ten from the final table.

**5. Why ask the countries API for only some fields?**
REST Countries v5 returns large nested objects and needs a bearer key. We request seven fields — common and
official name, alpha-2, alpha-3, CIOC, region, subregion — so the payload stays small and the run stays
fast. Result: 250 countries flattened, 44 with no CIOC code, and no code ever guessed.

**6. Why a log scale on medals against GDP?**
In 2024 the 86 countries with a GDP figure run from 689 million to 29.3 trillion dollars — seven orders of
magnitude — and medals run 1 to 126. On a linear axis every country piles into the left edge and the chart
says nothing. Log-log shows the shape: medals grow with the economy, but nowhere near proportionally.

**7. What does `rank_clean` do?**
A published rank of `1` stays 1. An empty rank cell is a tie, so it takes the last numeric rank above it.
A dash stays missing and does not shift the ranks after it. 372 blank cells fill, 1 dash stays empty — the
Individual Neutral Athletes in 2024.

**8. Why are Ceylon, Formosa and Taiwan unmapped?**
Because the reviewed mapping table says so: they are historical or contested team labels, and mapping them
would put them into the country rankings on a decision nobody recorded. They stay as their own rows with
`no_current_country`. If the team decides to map them, the edit is one row each in
`data/interim/team_mapping.csv`, and the data changes on purpose.

**9. What is the 2024 92-versus-91 discrepancy?**
The 2024 table parsed 92 team rows while its own totals row says 91 NOCs. We kept the parsed rows and wrote
the discrepancy down in the README's limitations. Deleting a row to match a summary line would be inventing
a cleaning rule to hide a source defect.

**10. How do you know the pipeline reproduces your data?**
Run it on a clean copy and diff: `git diff --stat data/final` prints nothing. All four final files hash
identically before and after. That is the strongest answer available: the code and the published dataset
agree, and anyone can re-check it in seven seconds.

---

## 4. If something goes wrong in the room

- **No internet:** the pipeline runs offline by default from `data/raw`. Nothing downloads unless you pass
  `--download`.
- **Their laptop is slow:** the run is seven seconds; the figures are the slowest stage. If pressed for
  time, `--stage validate` proves the checks alone.
- **Power BI won't open the .pbit:** open the HTML dashboard instead and say plainly that the .pbit is a
  template and needs the `ProjectFolder` parameter. It has been verified structurally, not opened in
  Desktop on this machine.
- **They ask about git history:** one commit, one author. Say so. Do not claim six people committed in
  stages; the per-student defense is where the split shows anyway.

---

## 5. What to say if they ask what is missing

Say it before they find it:

- No athlete-level data, so nothing here says *who* won, only which team did.
- No population or GDP before 1960, so 13 Games cannot be normalised.
- 21 teams have no current country and are excluded from country rankings by design.
- The repository history is a single commit; the work was split by role, not by commit.
