"""Generate visualization notes by running the pipeline's real figure stage."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.figures import make_all_figures


def main() -> None:
    """Run the same input checks and data-derived figure code used by the pipeline."""
    make_all_figures()


if __name__ == "__main__":
    main()
