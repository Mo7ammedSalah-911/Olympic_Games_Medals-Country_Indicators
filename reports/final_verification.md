# Final Project 7 Verification

| Item | Result | Evidence |
|---|---|---|
| required file: README.md | PASS | non-empty file exists |
| required file: requirements.txt | PASS | non-empty file exists |
| required file: config.yaml | PASS | non-empty file exists |
| required file: schedule.md | PASS | non-empty file exists |
| required file: data/raw/MANIFEST.csv | PASS | non-empty file exists |
| required file: data/interim/games_index.csv | PASS | non-empty file exists |
| required file: data/interim/wb_population_raw.csv | PASS | non-empty file exists |
| required file: data/interim/wb_gdp_raw.csv | PASS | non-empty file exists |
| required file: data/interim/wb_population_clean_wide.csv | PASS | non-empty file exists |
| required file: data/interim/wb_gdp_clean_wide.csv | PASS | non-empty file exists |
| required file: data/interim/team_mapping.csv | PASS | non-empty file exists |
| required file: data/interim/fuzzy_review.csv | PASS | non-empty file exists |
| required file: data/interim/indicators_long.csv | PASS | non-empty file exists |
| required file: data/interim/medals_stacked.csv | PASS | non-empty file exists |
| required file: reports/row_counts.csv | PASS | non-empty file exists |
| required file: reports/validation_report.md | PASS | non-empty file exists |
| required file: reports/cleaning_changelog.csv | PASS | non-empty file exists |
| required file: reports/decisions.md | PASS | non-empty file exists |
| required file: reports/scraping_report.md | PASS | non-empty file exists |
| required file: reports/text_processing_report.md | PASS | non-empty file exists |
| required file: reports/visualization_notes.md | PASS | non-empty file exists |
| required file: schedule.md | PASS | non-empty file exists |
| required file: logs/pipeline.log | PASS | non-empty file exists |
| Wikipedia cached HTML count | PASS | 30 cached HTML pages |
| REST Countries real API response | FAIL | saved raw response contains 0 country records |
| countries_api.csv | FAIL | required R2 country gate |
| country_crosswalk.csv | FAIL | required R2 crosswalk gate |
| stacked medals contract | PASS | 1431 stacked medal rows |
| integrated final table | FAIL | requires a real REST Countries country gate |
| final: egypt_case_study.csv | FAIL | non-empty final artifact |
| final: efficiency_ranking.csv | FAIL | non-empty final artifact |
| final: data_dictionary.csv | FAIL | non-empty final artifact |
| every row-count difference is zero | PASS |         source  raw  final  rejected  difference  wb_population  266    218        48           0         wb_gdp  266    218        48           0  medals_parsed 1431   1431         0           0 medals_stacked 1431   1431         0           0 |
| PNG: figure_4_egypt_medals.png | FAIL | PNG exists and is non-empty |
| PNG: figure_5_medals_vs_gdp.png | FAIL | PNG exists and is non-empty |
| PNG: figure_6_top15_medals_per_million.png | FAIL | PNG exists and is non-empty |
| PNG: figure_1_missingness_before_after.png | PASS | PNG exists and is non-empty |
| PNG: figure_2_population_before_after.png | PASS | PNG exists and is non-empty |
| PNG: figure_3_merge_counts.png | FAIL | PNG exists and is non-empty |
| historical team mapping inventory | PASS | observed 164 explicit NOC codes |

Summary: 29 PASS, 11 FAIL.
