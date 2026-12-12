# Visualization Notes

## Figure 1: Egypt medals across Games
Pending the integrated Egypt case-study dataset; 1960 RAU is not included because it remains `no_current_country`.
Decide whether the United Arab Republic should be assigned to Egypt before interpreting that historical gap.

## Figure 2: Medals against GDP
Pending the integrated final table and real country metadata for the configured Games year.
The log-log scatter excludes missing, zero, negative and non-finite values and will report the excluded count when real inputs exist.

## Figure 3: Top 15 medals per million people
Pending `efficiency_ranking.csv` from the real integrated medal data.
Countries will be sorted by medals per million for the configured Games year after teams sharing a country code are summed.

## Figure 4: Missing values before and after cleaning
Mean missingness across shared medal columns changed from 4.34% to 4.34% after cleaning.
The horizontal bars compare the same source columns before and after the cleaning stage.

## Figure 5: Population before and after aggregate removal
For 2024, the raw population series has 265 populated rows and the cleaned series has 217.
This box plot shows the population distribution before and after World Bank regional aggregates are removed.

## Figure 6: Main merge outcomes
Pending a real REST Countries `countries_api.csv` and the resulting `merge_log.json`.
The chart will compare matched, left-only and right-only rows from the medals-to-countries merge.
