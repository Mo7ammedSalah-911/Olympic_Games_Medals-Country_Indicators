"""Data quality: cleaning, merge evidence, reconciliation and validation checks."""

from __future__ import annotations

import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import streamlit as st  # noqa: E402

import data as datalib  # noqa: E402
from components import charts  # noqa: E402
from components import filters as filter_bar  # noqa: E402
from components import topnav  # noqa: E402
from components.layout import inject_css, empty_state, finding, note, page_header, section  # noqa: E402

inject_css()
topnav.render()

MAIN_MERGE = "medals_stacked_x_countries_api"

# The filters are drawn here for consistency with the other pages; this page reports the
# pipeline's own output for the whole dataset and does not use them.
filter_bar.sidebar(datalib.load_medals())

page_header(
    "Data quality",
    "What cleaning, merging and validation did to the data",
    "The three required quality charts, the row-count reconciliation, the validation checks and the "
    "cleaning change log. The sidebar filters do not apply here: this page reports the pipeline's own "
    "output for the whole dataset.",
)

section("Required chart: missing values before and after cleaning")

missing = datalib.missingness_before_after()
if missing.empty:
    empty_state("The parsed and cleaned medal tables are not available, so missingness cannot be compared.")
else:
    st.plotly_chart(
        charts.missingness_chart(missing),
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
        key="quality_required_missing",
    )
    before = float(missing["before"].mean())
    after = float(missing["after"].mean())
    finding(
        f"Across {len(missing)} shared medal columns the mean missing share went from {before:.2f}% before "
        f"cleaning to {after:.2f}% after, a fall of {before - after:.2f} percentage points."
    )
    note(
        "Before means the rows parsed from the source tables; after means data/interim/medals_clean.csv. "
        "Missing values here are structural (a column a Games edition does not have), not lost data."
    )

section("Required chart: population before and after aggregate removal")

values, year = datalib.population_before_after()
if values.empty:
    empty_state(f"The population tables do not contain a column for {year}.")
else:
    st.plotly_chart(
        charts.population_box(values, year),
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
        key="quality_required_population",
    )
    before_rows = int(values["Before aggregate removal"].notna().sum())
    after_rows = int(values["After aggregate removal"].notna().sum())
    finding(
        f"For {year} the raw population series has {before_rows} values and the cleaned series has "
        f"{after_rows} after removing {before_rows - after_rows} regional aggregates such as world regions."
    )
    note(
        "The y axis is logarithmic because populations run from thousands to over a billion. Removing the "
        "aggregates keeps regions from competing with countries in every per-capita ranking."
    )

section("Required chart: matched and one-side-only rows")

merge_log = datalib.load_merge_log()
if merge_log.empty:
    empty_state("The merge log is empty.")
else:
    names = list(merge_log["name"])
    default_index = names.index(MAIN_MERGE) if MAIN_MERGE in names else 0
    merge_name = st.selectbox(
        "Merge",
        options=names,
        index=default_index,
        help="The main merge joins the medal table to the country table; the second one brings in population and GDP.",
    )
    counts = datalib.merge_side_counts(merge_log.loc[merge_log["name"] == merge_name])
    st.plotly_chart(
        charts.merge_chart(counts),
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
        key="quality_required_merge",
    )
    row = merge_log.loc[merge_log["name"] == merge_name].iloc[0]
    finding(
        f"The {merge_name} merge kept {int(row['rows_after']):,} rows: {int(row['matched_rows']):,} matched, "
        f"{int(row['left_only_rows']):,} left-only and {int(row['right_only_rows']):,} right-only."
    )
    note(
        "Left-only rows are medal rows whose country has no match in the country table; right-only rows "
        "are country or indicator rows with no medal row. Neither is dropped: the left table keeps its "
        "row count, which the reconciliation below checks."
    )
    st.dataframe(
        merge_log.rename(
            columns={
                "name": "merge",
                "left_rows": "left rows",
                "right_rows": "right rows",
                "matched_rows": "matched",
                "left_only_rows": "left only",
                "right_only_rows": "right only",
                "rows_after": "rows after",
            }
        ),
        width="stretch",
        hide_index=True,
    )

section("Row count reconciliation")

row_counts = datalib.load_row_counts()
st.plotly_chart(
    charts.row_count_chart(row_counts),
    width="stretch",
    config={"displayModeBar": False, "responsive": True},
    key="quality_row_counts",
)
st.dataframe(row_counts, width="stretch", hide_index=True)
finding(
    "Every source reconciles: raw equals final plus rejected for all "
    f"{len(row_counts)} sources, and the medal table keeps all "
    f"{int(row_counts.loc[row_counts['source'] == 'medals_parsed', 'final'].iloc[0]):,} parsed rows."
    if (row_counts["difference"] == 0).all()
    else "At least one source does not reconcile: see the difference column."
)

section("Validation checks")

validation = datalib.load_validation()
if validation.empty:
    empty_state("No validation report was found.")
else:
    passed = int((validation["status"].str.upper() == "PASSED").sum())
    st.dataframe(validation, width="stretch", hide_index=True)
    finding(
        f"{passed} of {len(validation)} validation checks passed with "
        f"{int(validation['failing_rows'].fillna(0).sum()):,} failing rows in total."
    )

section("Cleaning change log")

changelog = datalib.load_changelog()
st.dataframe(changelog, width="stretch", hide_index=True, height=320)
steps = ", ".join(f"{step} ({count})" for step, count in changelog["step"].value_counts().items())
finding(f"The pipeline recorded {len(changelog)} cleaning changes: {steps}.")
