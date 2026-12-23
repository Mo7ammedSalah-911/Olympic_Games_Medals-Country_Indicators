# Trace drill

Three random final rows, seed 7, from `data/final/medals_by_games_team.csv` (1431 rows).

## Row 308: Japan (1956)

- Final record: gold 4, silver 10, bronze 5, total_calc 19, country_code JPN, mapping_type same
- Raw parsed record in `data/interim/medals_parsed/games_1956.csv`: `team_raw` 'Japan', `noc_code` JPN, `rank_raw` np.float64(10.0), medals 4/10/5, `host_flag` False, layout type2
- Raw page: 1956_medal_table.html: ...6_Summer_Olympics" title="Japan at the 1956 Summer Olympics">Japan 4 10 5 19 11 <th scope="row" style="background-color:inherit;co...
- Mapping decision in `data/interim/team_mapping.csv`: JPN -> JPN (same) - Direct NOC-to-CIOC match in country_crosswalk.csv
- Cleaned record: `team_clean` 'Japan', `rank_clean` 10.0
- Change-log steps that apply to this row:
  - `Text-1 footnote markers removed from the team label` on `team_text_clean`: 5 rows, example 'Greece [a]' -> 'Greece'
  - `Text-2 host marker removed from the team label` on `team_text_clean`: 30 rows, example 'Greece *' -> 'Greece'
  - `Text-3 parenthetical note or dagger marker removed from the team label` on `team_text_clean`: 135 rows, example 'Great Britain ‡' -> 'Great Britain'
  - `Text-4 name normalisation (unicode NFC, NBSP, whitespace)` on `team_clean`: 0 rows, example 'United States' -> 'United States'
  - `reject non-numeric games_year` on `games_year`: 0 rows, example 'no matching row' -> 'no matching row'
  - `reject empty team name` on `team_text_clean`: 0 rows, example 'no matching row' -> 'no matching row'
  - `reject team without NOC code` on `noc_code`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 missing or non-numeric gold rejected` on `gold`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 negative or fractional gold rejected` on `gold`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 missing or non-numeric silver rejected` on `silver`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 negative or fractional silver rejected` on `silver`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 missing or non-numeric bronze rejected` on `bronze`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 negative or fractional bronze rejected` on `bronze`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 missing or non-numeric total_raw rejected` on `total_raw`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 negative or fractional total_raw rejected` on `total_raw`: 0 rows, example 'no matching row' -> 'no matching row'
  - `drop repeated identical (Games, team) row` on `games_year+team`: 0 rows, example 'no matching row' -> 'no matching row'
  - `reject every row of a (Games, team) with different counts` on `games_year+team`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-6 no_current_country rows kept with empty country_code` on `country_code`: 59 rows, example 'Mixed team' -> 'empty country_code (row kept)'
  - `MV-6 attach reviewed country_code and mapping_type` on `country_code`: 1 rows, example 'Egypt' -> 'EGY'

## Row 663: Spain (1988)

- Final record: gold 1, silver 1, bronze 2, total_calc 4, country_code ESP, mapping_type same
- Raw parsed record in `data/interim/medals_parsed/games_1988.csv`: `team_raw` 'Spain', `noc_code` ESP, `rank_raw` np.float64(nan), medals 1/1/2, `host_flag` False, layout type1
- Raw page: 1988_medal_table.html: ...8_Summer_Olympics" title="Spain at the 1988 Summer Olympics">Spain 1 1 2 4 27 <th scope="row" style="background-color:inherit;colo...
- Mapping decision in `data/interim/team_mapping.csv`: ESP -> ESP (same) - Direct NOC-to-CIOC match in country_crosswalk.csv
- Cleaned record: `team_clean` 'Spain', `rank_clean` 25.0
- Change-log steps that apply to this row:
  - `Text-1 footnote markers removed from the team label` on `team_text_clean`: 5 rows, example 'Greece [a]' -> 'Greece'
  - `Text-2 host marker removed from the team label` on `team_text_clean`: 30 rows, example 'Greece *' -> 'Greece'
  - `Text-3 parenthetical note or dagger marker removed from the team label` on `team_text_clean`: 135 rows, example 'Great Britain ‡' -> 'Great Britain'
  - `Text-4 name normalisation (unicode NFC, NBSP, whitespace)` on `team_clean`: 0 rows, example 'United States' -> 'United States'
  - `reject non-numeric games_year` on `games_year`: 0 rows, example 'no matching row' -> 'no matching row'
  - `reject empty team name` on `team_text_clean`: 0 rows, example 'no matching row' -> 'no matching row'
  - `reject team without NOC code` on `noc_code`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 missing or non-numeric gold rejected` on `gold`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 negative or fractional gold rejected` on `gold`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 missing or non-numeric silver rejected` on `silver`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 negative or fractional silver rejected` on `silver`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 missing or non-numeric bronze rejected` on `bronze`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 negative or fractional bronze rejected` on `bronze`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 missing or non-numeric total_raw rejected` on `total_raw`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 negative or fractional total_raw rejected` on `total_raw`: 0 rows, example 'no matching row' -> 'no matching row'
  - `drop repeated identical (Games, team) row` on `games_year+team`: 0 rows, example 'no matching row' -> 'no matching row'
  - `reject every row of a (Games, team) with different counts` on `games_year+team`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-6 no_current_country rows kept with empty country_code` on `country_code`: 59 rows, example 'Mixed team' -> 'empty country_code (row kept)'
  - `MV-6 attach reviewed country_code and mapping_type` on `country_code`: 1 rows, example 'Egypt' -> 'EGY'

## Row 808: Namibia (1996)

- Final record: gold 0, silver 2, bronze 0, total_calc 2, country_code NAM, mapping_type same
- Raw parsed record in `data/interim/medals_parsed/games_1996.csv`: `team_raw` 'Namibia', `noc_code` NAM, `rank_raw` np.float64(55.0), medals 0/2/0, `host_flag` False, layout type1
- Raw page: 1996_medal_table.html: ...Summer_Olympics" title="Namibia at the 1996 Summer Olympics">Namibia 0 2 0 2 <th scope="row" style="background-color:inherit;color:inherit;t...
- Mapping decision in `data/interim/team_mapping.csv`: NAM -> NAM (same) - Direct NOC-to-CIOC match in country_crosswalk.csv
- Cleaned record: `team_clean` 'Namibia', `rank_clean` 55.0
- Change-log steps that apply to this row:
  - `Text-1 footnote markers removed from the team label` on `team_text_clean`: 5 rows, example 'Greece [a]' -> 'Greece'
  - `Text-2 host marker removed from the team label` on `team_text_clean`: 30 rows, example 'Greece *' -> 'Greece'
  - `Text-3 parenthetical note or dagger marker removed from the team label` on `team_text_clean`: 135 rows, example 'Great Britain ‡' -> 'Great Britain'
  - `Text-4 name normalisation (unicode NFC, NBSP, whitespace)` on `team_clean`: 0 rows, example 'United States' -> 'United States'
  - `reject non-numeric games_year` on `games_year`: 0 rows, example 'no matching row' -> 'no matching row'
  - `reject empty team name` on `team_text_clean`: 0 rows, example 'no matching row' -> 'no matching row'
  - `reject team without NOC code` on `noc_code`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 missing or non-numeric gold rejected` on `gold`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 negative or fractional gold rejected` on `gold`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 missing or non-numeric silver rejected` on `silver`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 negative or fractional silver rejected` on `silver`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 missing or non-numeric bronze rejected` on `bronze`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 negative or fractional bronze rejected` on `bronze`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 missing or non-numeric total_raw rejected` on `total_raw`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-1 negative or fractional total_raw rejected` on `total_raw`: 0 rows, example 'no matching row' -> 'no matching row'
  - `drop repeated identical (Games, team) row` on `games_year+team`: 0 rows, example 'no matching row' -> 'no matching row'
  - `reject every row of a (Games, team) with different counts` on `games_year+team`: 0 rows, example 'no matching row' -> 'no matching row'
  - `MV-6 no_current_country rows kept with empty country_code` on `country_code`: 59 rows, example 'Mixed team' -> 'empty country_code (row kept)'
  - `MV-6 attach reviewed country_code and mapping_type` on `country_code`: 1 rows, example 'Egypt' -> 'EGY'
