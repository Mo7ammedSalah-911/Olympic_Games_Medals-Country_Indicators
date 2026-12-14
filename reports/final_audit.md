# Final Project 7 Audit

| Stage/file | Error or finding | Owner | Fixed |
|---|---|---|---|
| `python -m pytest -q` | 185 tests pass. | R6 | Yes |
| `python -m src.pipeline --help` | Help and stage choices work. | R6 | Yes |
| `src/team_mapping.py` | Saved mapping merge indexed `team_original` incorrectly. | R4/R6 | Yes |
| `clean` | Cleaning and fuzzy-review stage now run. | R4/R5 | Yes |
| `transform` | 14388 indicator rows and 1431 stacked medal rows generated. | R5 | Yes |
| `scrape` | 30 cached Games parsed; 1431 rows; 0 live requests. | R3 | Yes |
| `validate` | 9 checks pass and 1 is skipped only because the R2 final table is absent. | R6 | Partial |
| REST Countries ingest | Saved/live response is a 313-byte v3 deprecation JSON object. | R2 | No |
| `countries_api.csv` | Missing real country records. | R2 | No |
| `country_crosswalk.csv` | Missing real REST Countries crosswalk. | R2 | No |
| `integrate` | Cannot run from saved data without `countries_api.csv`. | R2 | No |
| `analysis` | Cannot run without `medals_by_games_team.csv`. | R5 | No |
| `figures` | Figures 4-6 and Figure 3 cannot run without merge/final outputs. | R5/R2 | No |
| `fresh_copy_test.py` | Fails because README final-table-contract is pending; external R2 gate is absent. | R1/R6 | No |
| `git shortlog -sn` | Not a Git repository in this checkout, so no author counts are available. | R6 | No |

The stale `data/interim/medals_cleaned/` directory was removed after the audit.
