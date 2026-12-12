"""Command-line entry point for the project pipeline."""

import argparse
from collections.abc import Callable
from typing import Any

from .analysis import analysis_stage
from .clean import clean_stage
from .config import PROJECT_ROOT, get
from .data_dictionary import data_dictionary_stage
from .logging_setup import get_logger
from .fetch_restcountries import MissingRawDataError, fetch_restcountries
from .figures import make_all_figures
from .ingest_worldbank import ingest_worldbank
from .integrate import MissingDependencyError, integrate_stage
from .reconcile import validate_all
from .scrape_medals import scrape_stage
from .transform import transform_stage

LOGGER = get_logger("pipeline")

STAGES: dict[str, Callable[..., Any]] = {}


def ingest_all(offline: bool = False, download: bool = False,
               sample_n: int | None = None, **kwargs: Any) -> None:
    """Ingest World Bank (R1) and REST Countries (R2) data."""
    raw_dir = PROJECT_ROOT / str(get("paths", "raw"))
    worldbank_archives = [
        raw_dir / "SP.POP.TOTL.zip",
        raw_dir / "NY.GDP.MKTP.CD.zip",
    ]
    reuse_worldbank = all(path.exists() for path in worldbank_archives)
    ingest_worldbank(
        offline=offline or reuse_worldbank,
        download=download and not reuse_worldbank,
        sample_n=sample_n,
        **kwargs,
    )
    restcountries_raw = raw_dir / "restcountries_all.json"
    reuse_restcountries = restcountries_raw.exists()
    try:
        fetch_restcountries(
            offline=offline or (download and reuse_restcountries),
            download=download and not reuse_restcountries,
            sample_n=sample_n,
        )
    except MissingRawDataError as error:
        LOGGER.error("REST Countries input is unavailable: %s", error)


def integrate_and_dictionary(offline: bool = False, download: bool = False,
                             sample_n: int | None = None, **kwargs: Any) -> None:
    """Create the final table before publishing its data dictionary."""
    integrate_stage(offline=offline, download=download, sample_n=sample_n, **kwargs)
    data_dictionary_stage(sample_n=sample_n)


STAGES["ingest"] = ingest_all
STAGES["scrape"] = scrape_stage
STAGES["clean"] = clean_stage
STAGES["transform"] = transform_stage
STAGES["integrate"] = integrate_and_dictionary
STAGES["analysis"] = analysis_stage
STAGES["validate"] = validate_all
STAGES["figures"] = make_all_figures


def parse_args() -> argparse.Namespace:
    """Parse and return command-line arguments."""
    parser = argparse.ArgumentParser(description="Olympic Games data pipeline")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="Use saved raw data only (the default)")
    mode.add_argument("--download", action="store_true", help="Allow and register downloads")
    parser.add_argument("--stage", choices=list(STAGES), help="Run one named stage")
    parser.add_argument("--sample", type=int, default=None, help="Download only N records per source")
    args = parser.parse_args()
    if args.sample is not None and args.sample < 1:
        parser.error("--sample must be a positive integer")
    return args


def main() -> int:
    """Run one or all stages."""
    args = parse_args()
    offline = args.offline or not args.download
    if args.stage:
        try:
            STAGES[args.stage](offline=offline, download=args.download, sample_n=args.sample)
        except MissingDependencyError as error:
            LOGGER.error("stage %s cannot run:\n%s", args.stage, error)
            return 2
        except RuntimeError as error:
            if args.stage != "validate":
                raise
            LOGGER.error("Validation failed; stopping pipeline: %s", error)
            return 1
    else:
        for name, stage in STAGES.items():
            try:
                stage(offline=offline, download=args.download, sample_n=args.sample)
            except MissingDependencyError as error:
                LOGGER.error("stage %s skipped, missing upstream inputs:\n%s", name, error)
            except RuntimeError as error:
                if name != "validate":
                    raise
                LOGGER.error("Validation failed; stopping pipeline: %s", error)
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
