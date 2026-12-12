"""Tests for pipeline stage order and fail-fast behavior."""

from argparse import Namespace

import src.pipeline as pipeline
from src.integrate import MissingDependencyError


def test_pipeline_registers_stages_in_dependency_order() -> None:
    assert list(pipeline.STAGES) == [
        "ingest", "scrape", "clean", "transform", "integrate",
        "analysis", "validate", "figures",
    ]


def test_single_stage_missing_dependency_returns_nonzero(monkeypatch) -> None:
    def missing_input(**_kwargs):
        raise MissingDependencyError("countries_api.csv is missing")

    monkeypatch.setattr(pipeline, "parse_args", lambda: Namespace(
        stage="integrate", offline=True, download=False, sample=None
    ))
    monkeypatch.setitem(pipeline.STAGES, "integrate", missing_input)

    assert pipeline.main() == 2
