"""Tests for plotting behavior that matters to the log-scale figure."""

import pandas as pd
import json
import pytest

from src.plot_utils import save_scatter_plot


def test_log_scatter_drops_zero_and_missing_values(tmp_path, monkeypatch) -> None:
    """Log-scale axes must exclude invalid values instead of failing or plotting infinities."""
    import src.plot_utils as plot_utils

    monkeypatch.setattr(
        plot_utils, "_figure_path",
        lambda name, output_dir=None: (output_dir or tmp_path) / name,
    )
    frame = pd.DataFrame({
        "gdp": [100.0, 0.0, None, 25.0],
        "medals": [2.0, 4.0, 3.0, 0.0],
    })

    path, plotted, dropped = save_scatter_plot(
        frame, "gdp", "medals", "scatter.png", "GDP and medals",
        "GDP (US dollars)", "Medals (count)", log_x=True, log_y=True,
    )

    assert path.is_file()
    assert plotted == 1
    assert dropped == 3


@pytest.mark.parametrize("sample_n", [None, 1])
def test_make_all_figures_creates_six_nonempty_pngs(
    tmp_path, monkeypatch, sample_n
) -> None:
    """Run the full figure stage against small temporary inputs, not production outputs."""
    import src.cleaning_figures as cleaning_figures
    import src.figures as figures
    import src.plot_utils as plot_utils

    for module in (cleaning_figures, figures, plot_utils):
        monkeypatch.setattr(module, "PROJECT_ROOT", tmp_path)
    interim = tmp_path / "data" / "interim"
    final = tmp_path / "data" / "final"
    reports = tmp_path / "reports"
    sample_interim = interim / "sample" if sample_n is not None else interim
    sample_final = final / "sample" if sample_n is not None else final
    sample_interim.mkdir(parents=True, exist_ok=True)
    parsed_dir = interim / "medals_parsed"
    if sample_n is not None:
        parsed_dir = parsed_dir / "sample"
    parsed_dir.mkdir(parents=True)
    sample_final.mkdir(parents=True)

    parsed = pd.DataFrame({
        "games_year": [2024, 2024],
        "rank_raw": ["1", "2"],
        "gold": [1, 0],
        "silver": [0, 1],
        "bronze": [0, 0],
        "total_raw": [1, 1],
        "host_flag": [False, False],
    })
    parsed.to_csv(parsed_dir / "games_2024.csv", index=False)
    parsed.to_csv(sample_interim / "medals_clean.csv", index=False)
    pd.DataFrame({"2024": [100, 200, None]}).to_csv(
        interim / ("wb_population_raw_sample.csv" if sample_n is not None else "wb_population_raw.csv"),
        index=False,
    )
    pd.DataFrame({"2024": [100, 200]}).to_csv(
        sample_interim / "wb_population_clean_wide.csv", index=False
    )
    pd.DataFrame({"2024": [10, 20, None]}).to_csv(
        interim / ("wb_gdp_raw_sample.csv" if sample_n is not None else "wb_gdp_raw.csv"),
        index=False,
    )
    pd.DataFrame({"2024": [10, 20]}).to_csv(
        sample_interim / "wb_gdp_clean_wide.csv", index=False
    )

    country_codes = [f"C{i:02d}" for i in range(15)]
    pd.DataFrame({
        "country_code": country_codes,
        "name_common": [f"Country {i:02d}" for i in range(15)],
        "games_year": [2024] * 15,
        "total_calc": list(range(1, 16)),
        "gdp_usd": [1_000_000_000 + i * 1_000_000 for i in range(15)],
        "population": [2_000_000] * 15,
    }).to_csv(sample_final / "medals_by_games_team.csv", index=False)
    pd.DataFrame({
        "games_year": [1928, 1932, 2024],
        "team_original": ["Egypt", "Egypt", "Egypt"],
        "total_calc": [1, 0, 5],
    }).to_csv(sample_final / "egypt_case_study.csv", index=False)
    pd.DataFrame({
        "country_code": country_codes,
        "name_common": [f"Country {i:02d}" for i in range(15)],
        "games_year": [2024] * 15,
        "total_calc": list(range(15, 0, -1)),
        "medals_per_million": [float(value) for value in range(15, 0, -1)],
        "medals_per_billion_gdp": [1.0] * 15,
        "rank": list(range(1, 16)),
    }).to_csv(sample_final / "efficiency_ranking.csv", index=False)
    merge_log = [{
        "name": "medals_stacked_x_countries_api",
        "keys": ["country_code"],
        "expected": "many_to_one",
        "left_rows": 15,
        "right_rows": 15,
        "matched_rows": 14,
        "left_only_rows": 1,
        "right_only_rows": 1,
        "rows_after": 15,
    }]
    log_path = sample_interim / "merge_log.json"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(merge_log), encoding="utf-8")

    figures.make_all_figures(sample_n=sample_n)

    output = reports / "sample" / "figures" if sample_n is not None else reports / "figures"
    expected = {
        "figure_1_missingness_before_after.png",
        "figure_2_population_before_after.png",
        "figure_3_merge_counts.png",
        "figure_4_egypt_medals.png",
        "figure_5_medals_vs_gdp.png",
        "figure_6_top15_medals_per_million.png",
    }
    files = {path.name for path in output.glob("*.png")}
    assert files == expected
    assert all((output / name).stat().st_size > 0 for name in expected)
    notes_path = reports / "sample" / "visualization_notes.md" if sample_n is not None else reports / "visualization_notes.md"
    assert notes_path.read_text(encoding="utf-8").count("## Figure ") == 6
    if sample_n is not None:
        assert not (reports / "figures").exists()
