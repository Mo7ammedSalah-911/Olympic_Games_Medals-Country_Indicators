"""Small pandas plotting helpers shared by the cleaning and analysis figures."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .config import PROJECT_ROOT, get
from .logging_setup import get_logger


LOGGER = get_logger("plot_utils")


def _figure_path(filename: str, output_dir: Path | None = None) -> Path:
    """Resolve the configured figures directory so plots are reproducible from any checkout."""
    directory = output_dir or (PROJECT_ROOT / str(get("paths", "figures")))
    directory.mkdir(parents=True, exist_ok=True)
    return directory / filename


def save_bar_plot(
    frame: pd.DataFrame,
    category: str,
    value: str,
    filename: str,
    title: str,
    x_label: str,
    y_label: str,
    horizontal: bool = False,
    ascending: bool = True,
    limit: int | None = None,
    sort_by: str | None = None,
    output_dir: Path | None = None,
) -> tuple[Path, pd.DataFrame]:
    """Sort categories before plotting so comparisons are easy to read and defend."""
    required = {category, value}
    if not required.issubset(frame.columns):
        raise KeyError(f"Bar plot needs columns: {sorted(required)}")
    sort_column = sort_by if sort_by in frame.columns else value
    plotted = frame[[category, value] + (
        [sort_column] if sort_column not in {category, value} else []
    )].dropna(subset=[category, value]).sort_values(
        sort_column, ascending=ascending, kind="stable"
    )
    if limit is not None:
        plotted = plotted.head(limit)
    chart = plotted.set_index(category)[[value]]
    ax = chart.plot(
        kind="barh" if horizontal else "bar",
        legend=False,
        figsize=(9, max(4, len(chart) * 0.28)) if horizontal else (9, 5),
        color="#4C78A8",
    )
    ax.set_title(title)
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.figure.tight_layout()
    path = _figure_path(filename, output_dir)
    ax.figure.savefig(path)
    plt.close(ax.figure)
    LOGGER.info("Saved figure %s with %d plotted categories", path, len(plotted))
    return path, plotted


def save_grouped_bar_plot(
    frame: pd.DataFrame,
    category: str,
    filename: str,
    title: str,
    x_label: str,
    y_label: str,
    sort_by: str | None = None,
    ascending: bool = True,
    output_dir: Path | None = None,
) -> tuple[Path, pd.DataFrame]:
    """Draw sorted before/after series together so cleaning differences remain visible."""
    value_columns = [column for column in frame.columns if column != category]
    if not value_columns or category not in frame.columns:
        raise KeyError("Grouped bar plot needs a category and at least one value column")
    sort_column = sort_by if sort_by in frame.columns else category
    plotted = frame[[category] + value_columns].sort_values(
        sort_column, ascending=ascending, kind="stable"
    )
    ax = plotted.set_index(category)[value_columns].plot(
        kind="barh", figsize=(9, max(4, len(plotted) * 0.32))
    )
    ax.set_title(title)
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.figure.tight_layout()
    path = _figure_path(filename, output_dir)
    ax.figure.savefig(path)
    plt.close(ax.figure)
    LOGGER.info("Saved grouped figure %s with %d categories", path, len(plotted))
    return path, plotted


def save_scatter_plot(
    frame: pd.DataFrame,
    x: str,
    y: str,
    filename: str,
    title: str,
    x_label: str,
    y_label: str,
    log_x: bool = False,
    log_y: bool = False,
    label_column: str | None = None,
    label_top_n: int = 0,
    output_dir: Path | None = None,
) -> tuple[Path, int, int]:
    """Drop invalid and log-incompatible values before plotting to avoid misleading points."""
    required = {x, y}
    if not required.issubset(frame.columns):
        raise KeyError(f"Scatter plot needs columns: {sorted(required)}")
    columns = [x, y] + (
        [label_column] if label_column is not None and label_column in frame else []
    )
    plotted = frame[columns].copy()
    plotted[x] = pd.to_numeric(plotted[x], errors="coerce")
    plotted[y] = pd.to_numeric(plotted[y], errors="coerce")
    finite_x = plotted[x].notna() & plotted[x].ne(float("inf")) & plotted[x].ne(float("-inf"))
    finite_y = plotted[y].notna() & plotted[y].ne(float("inf")) & plotted[y].ne(float("-inf"))
    valid = finite_x & finite_y
    if log_x:
        valid &= plotted[x] > 0
    if log_y:
        valid &= plotted[y] > 0
    plotted = plotted.loc[valid]
    if plotted.empty:
        raise ValueError("Scatter plot has no finite observations after filtering")
    dropped = len(frame) - len(plotted)
    ax = plotted.plot(
        kind="scatter",
        x=x,
        y=y,
        logx=log_x,
        logy=log_y,
        figsize=(8, 5),
        color="#4C78A8",
    )
    ax.set_title(title)
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    if label_column in plotted and label_top_n > 0:
        for _, row in plotted.nlargest(label_top_n, y).iterrows():
            ax.annotate(str(row[label_column]), (row[x], row[y]), xytext=(4, 3),
                        textcoords="offset points", fontsize=8)
    ax.figure.tight_layout()
    path = _figure_path(filename, output_dir)
    ax.figure.savefig(path)
    plt.close(ax.figure)
    LOGGER.info("Saved scatter %s: plotted=%d dropped=%d", path, len(plotted), dropped)
    return path, len(plotted), dropped


def save_box_plot(
    frame: pd.DataFrame,
    filename: str,
    title: str,
    x_label: str,
    y_label: str,
    output_dir: Path | None = None,
) -> tuple[Path, pd.DataFrame]:
    """Compare distributions with pandas plotting while leaving source values unchanged."""
    plotted = frame.select_dtypes(include="number").dropna(axis=1, how="all")
    if plotted.empty:
        raise ValueError("Box plot has no numeric observations")
    ax = plotted.plot(kind="box", figsize=(8, 5))
    ax.set_title(title)
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.figure.tight_layout()
    path = _figure_path(filename, output_dir)
    ax.figure.savefig(path)
    plt.close(ax.figure)
    LOGGER.info("Saved box plot %s with %d numeric groups", path, len(plotted.columns))
    return path, plotted
