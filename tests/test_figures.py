"""Tests for plotting behavior that matters to the log-scale figure."""

import pandas as pd

from src.plot_utils import save_scatter_plot


def test_log_scatter_drops_zero_and_missing_values(tmp_path, monkeypatch) -> None:
    """Log-scale axes must exclude invalid values instead of failing or plotting infinities."""
    import src.plot_utils as plot_utils

    monkeypatch.setattr(plot_utils, "_figure_path", lambda name: tmp_path / name)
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
