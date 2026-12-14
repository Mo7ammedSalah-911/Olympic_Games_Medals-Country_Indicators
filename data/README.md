# data/

Every data artefact the pipeline reads or writes, split by trust level: `raw` is never edited, `interim` is work in progress, `rejected` holds every dropped row with a reason, `final` is the published dataset.

## What is here


Sub-folders: `final/`, `interim/`, `raw/`, `reference/`, `rejected/`

Kept in step with the pipeline: this folder is written by code, not by hand. If a file here disagrees with a report in `reports/`, the report is right and the file needs a re-run.
