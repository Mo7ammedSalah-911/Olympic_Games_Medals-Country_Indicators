# Open me — Olympic Games Power BI dashboard

1. The zip is one folder. Unzip it somewhere simple, like `C:\Projects\` (not inside OneDrive, not on the Desktop). Nothing else to move.
2. Double-click **Olympic_Games_Dashboard.pbit**. It opens in Power BI Desktop.
3. If it shows a "Refresh" prompt or a yellow bar, click **Refresh**. There is nothing to type and nothing to point at: the data is inside this file.
4. Wait about ten seconds. Six page tabs appear at the bottom: **Overview, Nations, Efficiency, Egypt, Hosts, Data quality**.
5. Compare with the pictures in `..\screenshots\`: page 1 should look like `page-overview.png`.
6. A page looks empty? **Home → Refresh**. Still empty? **Home → Refresh** again and read the first line of the error list — send that line back.

## The other file, `Olympic_Games_Dashboard_live.pbit`

This one is the live version: it reads the CSV files instead of carrying them inside, which is what to show if you are asked how the dashboard connects to the pipeline.

1. Open it. When it asks for **ProjectFolder**, click **Browse** and pick the project root — the folder that contains `data` and `powerbi` (one level above this `powerbi` folder).
2. It does not ask? **Home → Transform data → Edit parameters → ProjectFolder**, put the same folder path in, **OK**, then **Refresh**.
3. Then **File → Save as → .pbix**. The `.pbix` is the file you submit; a `.pbit` is only a template.

## If nothing opens at all

A `.pbit` opens in **Power BI Desktop only**. Not in the browser, not in Excel, not by uploading it to the Power BI service. If Power BI Desktop is not installed, get it free from the Microsoft Store or `powerbi.microsoft.com/desktop`, then double-click the file again.

## What is in this folder

| Path | What it is |
|---|---|
| `Olympic_Games_Dashboard.pbit` | The dashboard with its data inside. Open this one first. |
| `Olympic_Games_Dashboard_live.pbit` | The same dashboard, reading the CSVs through the `ProjectFolder` parameter instead of carrying them. |
| `..\data\final\medals_by_games_team.csv` | 1,431 rows: every team's medals at every Games, with population and GDP joined. |
| `..\data\final\efficiency_ranking.csv` | Medals per million people and per billion dollars, per country per Games. |
| `..\data\final\egypt_case_study.csv` | The Egypt rows. |
| `..\data\final\data_dictionary.csv` | One line per column. |
| `model\quality_checks.csv` | The ten validation checks, re-run on the final data. |
| `measures.dax` | All 24 measures as text, if you want to read or copy them. |
| `OlympicTheme-6f2c41a8.json` | The report theme: ink canvas, gold / silver / bronze, one type ramp. |
| `README.md` (this folder) | The long version: what each page holds, and how the file was built. |
| `..\screenshots\page-*.png` | The six pages, so you can check what you see against what you should see. |
