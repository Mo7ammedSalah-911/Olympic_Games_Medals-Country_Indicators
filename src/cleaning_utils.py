"""Cleaning utilities placeholder for R4."""

from pathlib import Path
from datetime import datetime
import re
import pandas as pd
import yaml


CHANGELOG_COLUMNS = ["step", "column", "rule", "rows_affected", "before", "after"]


def load_config(config_path="config.yaml"):
    """Load project settings so cleaning rules stay reviewable outside the source code."""
    config_path = Path(config_path)

    if not config_path.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path}"
        )

    with open(config_path, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    return config


def get_project_path(path_key, config_path="config.yaml"):
    """Resolve a configured project directory so cleaning outputs stay portable."""
    config_path = Path(config_path).resolve()
    project_root = config_path.parent

    config = load_config(config_path)

    relative_path = config["paths"][path_key]

    return project_root / relative_path


def log_step(
    step,
    column,
    rule,
    rows_affected,
    before,
    after,
    reports_dir: Path | None = None,
):
    """Append each cleaning change so dropped or modified records can be explained later."""
    reports_dir = reports_dir or get_project_path("reports")
    reports_dir.mkdir(parents=True, exist_ok=True)

    changelog_path = reports_dir / "cleaning_changelog.csv"

    log_entry = pd.DataFrame([{
        "step": step,
        "column": column,
        "rule": rule,
        "rows_affected": rows_affected,
        "before": before,
        "after": after
    }], columns=CHANGELOG_COLUMNS)
    if changelog_path.exists():
        existing = pd.read_csv(changelog_path)
        if set(CHANGELOG_COLUMNS).issubset(existing.columns):
            existing = existing[CHANGELOG_COLUMNS].drop_duplicates(keep="last")
            existing = existing.loc[
                ~(
                    existing["step"].eq(step)
                    & existing["column"].eq(column)
                    & existing["rule"].eq(rule)
                )
            ]
            log_entry = pd.concat([existing, log_entry], ignore_index=True)
    log_entry.to_csv(changelog_path, index=False, encoding="utf-8")

    return changelog_path


def reject_rows(df, reason, source):
    """Save rejected records with a reason so reconciliation never silently loses source rows."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")

    rejected_dir = get_project_path("rejected")
    rejected_dir.mkdir(parents=True, exist_ok=True)

    source_name = Path(str(source)).stem
    source_name = re.sub(r"[^A-Za-z0-9_-]", "_", source_name)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    output_path = rejected_dir / (
        f"{source_name}_rejected_{timestamp}.csv"
    )

    rejected_df = df.copy()

    
    rejected_df["reject_reason"] = reason

    rejected_df.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig"
    )

    return output_path
