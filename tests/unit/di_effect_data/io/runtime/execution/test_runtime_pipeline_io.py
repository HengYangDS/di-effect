"""Tests for IO runtime pipeline execution."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

import pytest

from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.pipeline.dsl.steps import extract_step
from di_effect_data.pipeline.dsl.steps import load_step
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step

# ============================================================================
# Private Helpers
# ============================================================================


@step(name='transform', inputs=('raw',), outputs=('curated',))
def _transform(rows: List[int]) -> List[int]:
    return [value * 2 for value in rows]


# ============================================================================
# Tests
# ============================================================================


def test_run_pipeline_with_io_executes_etl() -> None:
    source_meta = {'source.type': 'file', 'source.path': '/tmp/source', 'source.format': 'csv'}
    sink_meta = {'sink.type': 'file', 'sink.path': '/tmp/sink', 'sink.format': 'csv'}

    manager = IOManager()
    manager.register_source('file', lambda _meta: [1, 2])
    manager.register_sink('file', lambda _meta, rows: sum(rows))

    spec = (
        pipeline('etl')
        .steps(
            extract_step(name='extract', source=source_meta, outputs=('raw',)),
            _transform,
            load_step(name='load', inputs=('curated',), sink=sink_meta),
        )
        .build()
    )

    result = run_pipeline_with_io(spec, manager)
    assert result.datasets['raw'] == [1, 2]
    assert result.datasets['curated'] == [2, 4]
    assert result.results['load'] == 6


def test_run_pipeline_with_io_executes_multi_sink() -> None:
    manager = IOManager()
    manager.register_source('file', lambda _meta: [1, 2])
    manager.register_sink('file', lambda _meta, rows: sum(rows))

    extract = extract_step(
        name='extract',
        source={'source.type': 'file', 'source.path': '/tmp/source', 'source.format': 'csv'},
        outputs=('raw',),
    )

    @step(name='transform', inputs=('raw',), outputs=('curated',))
    def transform(rows: List[int]) -> List[int]:
        return [value * 2 for value in rows]

    load_a = load_step(
        name='load_a',
        inputs=('curated',),
        sink={'sink.type': 'file', 'sink.path': '/tmp/load_a', 'sink.format': 'csv'},
    )
    load_b = load_step(
        name='load_b',
        inputs=('curated',),
        sink={'sink.type': 'file', 'sink.path': '/tmp/load_b', 'sink.format': 'csv'},
    )

    spec = pipeline('fanout').steps(extract, transform, load_a, load_b).build()
    result = run_pipeline_with_io(spec, manager)
    assert result.datasets['curated'] == [2, 4]
    assert result.results['load_a'] == 6
    assert result.results['load_b'] == 6


def test_run_pipeline_with_io_uses_step_name_when_outputs_missing() -> None:
    manager = IOManager()
    manager.register_source('file', lambda _meta: [1])
    manager.register_sink('file', lambda _meta, rows: rows[0])

    extract = extract_step(
        name='extract',
        source={'source.type': 'file', 'source.path': '/tmp/source', 'source.format': 'csv'},
    )

    @step(name='transform', inputs=('extract',))
    def transform(rows: List[int]) -> List[int]:
        return [rows[0] + 1]

    spec = (
        pipeline('etl')
        .steps(
            extract,
            transform,
            load_step(
                name='load',
                inputs=('transform',),
                sink={'sink.type': 'file', 'sink.path': '/tmp/sink', 'sink.format': 'csv'},
            ),
        )
        .build()
    )

    result = run_pipeline_with_io(spec, manager)
    assert result.datasets['extract'] == [1]
    assert result.results['load'] == 2


def test_run_pipeline_with_io_raises_on_missing_input() -> None:
    manager = IOManager()

    @step(name='transform', inputs=('missing',))
    def transform(rows: List[object]) -> List[object]:
        return rows

    spec = pipeline('etl').steps(transform).build()
    with pytest.raises(KeyError):
        run_pipeline_with_io(spec, manager)


def test_run_pipeline_with_io_skips_output_when_missing() -> None:
    manager = IOManager()

    @step(name='no_output')
    def no_output() -> int:
        return 1

    spec = pipeline('etl').steps(no_output).build()
    result = run_pipeline_with_io(spec, manager)
    assert result.results['no_output'] == 1
    assert 'no_output' not in result.datasets


def test_run_pipeline_with_io_requires_sink_inputs() -> None:
    manager = IOManager()
    manager.register_sink('file', lambda _meta, _rows: 0)
    spec = (
        pipeline('etl')
        .steps(
            load_step(
                name='load',
                sink={'sink.type': 'file', 'sink.path': '/tmp/sink', 'sink.format': 'csv'},
            )
        )
        .build()
    )
    with pytest.raises(ValueError):
        run_pipeline_with_io(spec, manager)
