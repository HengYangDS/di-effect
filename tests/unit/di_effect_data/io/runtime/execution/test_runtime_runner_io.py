"""Tests for the IO runtime runner facade."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.runtime.execution.runner import PipelineIORunner
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline

# ============================================================================
# Tests
# ============================================================================


def test_pipeline_io_runner_wraps_manager() -> None:
    manager = IOManager()
    manager.register_source("file", lambda _meta: [1])
    manager.register_sink("file", lambda _meta, rows: rows[0])

    spec = (
        pipeline("etl")
        .steps(
            extract_step(
                name="extract",
                source={
                    "source.type": "file",
                    "source.path": "/tmp/source",
                    "source.format": "csv",
                },
                outputs=("raw",),
            ),
            load_step(
                name="load",
                inputs=("raw",),
                sink={"sink.type": "file", "sink.path": "/tmp/sink", "sink.format": "csv"},
            ),
        )
        .build()
    )

    runner = PipelineIORunner(manager)
    result = runner.run(spec)
    assert result.results["load"] == 1
