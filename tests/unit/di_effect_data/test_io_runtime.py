"""Tests for IO runtime helpers."""

import pytest

from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import PipelineIORunner
from di_effect_data.io_runtime import io_pipeline
from di_effect_data.io_runtime import run_pipeline_with_io
from di_effect_data.pipeline import extract_step
from di_effect_data.pipeline import load_step
from di_effect_data.pipeline import pipeline
from di_effect_data.pipeline import step


@step(name='transform', inputs=('raw',), outputs=('curated',))
def _transform(rows):
    return [value * 2 for value in rows]


def test_run_pipeline_with_io_executes_etl():
    source_meta = {'source.type': 'demo', 'source.path': '/tmp/source'}
    sink_meta = {'sink.type': 'demo', 'sink.path': '/tmp/sink'}

    manager = IOManager()
    manager.register_source('demo', lambda _meta: [1, 2])
    manager.register_sink('demo', lambda _meta, rows: sum(rows))

    spec = (
        pipeline('etl')
        .steps(
            extract_step(name='extract', source=source_meta, outputs=('raw',)),
            _transform,
            load_step(name='load', inputs=('curated',), sink=sink_meta),
        )
        .connect('extract', 'transform')
        .fanout('transform', 'load')
        .build()
    )

    result = run_pipeline_with_io(spec, manager)
    assert result.datasets['raw'] == [1, 2]
    assert result.datasets['curated'] == [2, 4]
    assert result.results['load'] == 6


def test_io_pipeline_runs_spec_with_defaults():
    manager = IOManager()
    manager.register_source('demo', lambda _meta: [1, 2])
    manager.register_sink('demo', lambda _meta, rows: sum(rows))

    source = extract_step(name='extract', source={'source.type': 'demo'}, outputs=('raw',))
    sink = load_step(name='load', inputs=('raw',), sink={'sink.type': 'demo'})
    result = io_pipeline('simple', manager, source, sink)
    assert result.datasets['raw'] == [1, 2]
    assert result.results['load'] == 3


def test_io_pipeline_fanout_executes():
    manager = IOManager()
    manager.register_source('demo', lambda _meta: [1, 2])
    manager.register_sink('demo', lambda _meta, rows: sum(rows))

    extract = extract_step(name='extract', source={'source.type': 'demo'}, outputs=('raw',))

    @step(name='transform', inputs=('raw',), outputs=('curated',))
    def transform(rows):
        return [value * 2 for value in rows]

    load_a = load_step(name='load_a', inputs=('curated',), sink={'sink.type': 'demo'})
    load_b = load_step(name='load_b', inputs=('curated',), sink={'sink.type': 'demo'})

    result = io_pipeline(
        'fanout',
        manager,
        extract,
        transform,
        load_a,
        load_b,
        fanout_upstream='transform',
        fanout_downstreams=('load_a', 'load_b'),
    )
    assert result.datasets['curated'] == [2, 4]
    assert result.results['load_a'] == 6
    assert result.results['load_b'] == 6


def test_io_pipeline_fanout_requires_pair():
    manager = IOManager()
    with pytest.raises(ValueError):
        io_pipeline('bad', manager, fanout_upstream='extract')
    with pytest.raises(ValueError):
        io_pipeline('bad', manager, fanout_downstreams=('load',))


def test_pipeline_io_runner_wraps_manager():
    manager = IOManager()
    manager.register_source('demo', lambda _meta: [1])
    manager.register_sink('demo', lambda _meta, rows: rows[0])

    spec = (
        pipeline('etl')
        .steps(
            extract_step(name='extract', source={'source.type': 'demo'}, outputs=('raw',)),
            load_step(name='load', inputs=('raw',), sink={'sink.type': 'demo'}),
        )
        .build()
    )

    runner = PipelineIORunner(manager)
    result = runner.run(spec)
    assert result.results['load'] == 1


def test_run_pipeline_with_io_uses_step_name_when_outputs_missing():
    manager = IOManager()
    manager.register_source('demo', lambda _meta: [1])
    manager.register_sink('demo', lambda _meta, rows: rows[0])

    extract = extract_step(name='extract', source={'source.type': 'demo'})

    @step(name='transform', inputs=('extract',))
    def transform(rows):
        return [rows[0] + 1]

    spec = (
        pipeline('etl')
        .steps(extract, transform, load_step(name='load', inputs=('transform',), sink={'sink.type': 'demo'}))
        .connect('extract', 'transform')
        .fanout('transform', 'load')
        .build()
    )

    result = run_pipeline_with_io(spec, manager)
    assert result.datasets['extract'] == [1]
    assert result.results['load'] == 2


def test_run_pipeline_with_io_raises_on_missing_input():
    manager = IOManager()

    @step(name='transform', inputs=('missing',))
    def transform(rows):
        return rows

    spec = pipeline('etl').steps(transform).build()
    with pytest.raises(KeyError):
        run_pipeline_with_io(spec, manager)


def test_run_pipeline_with_io_skips_output_when_missing():
    manager = IOManager()

    @step(name='no_output')
    def no_output():
        return 1

    spec = pipeline('etl').steps(no_output).build()
    result = run_pipeline_with_io(spec, manager)
    assert result.results['no_output'] == 1
    assert 'no_output' not in result.datasets


def test_io_manager_requires_source_type():
    manager = IOManager()
    with pytest.raises(ValueError):
        manager.read({})


def test_io_manager_requires_sink_type():
    manager = IOManager()
    with pytest.raises(ValueError):
        manager.write({}, [])


def test_io_manager_missing_handlers():
    manager = IOManager()
    with pytest.raises(KeyError):
        manager.read({'source.type': 'missing'})
    with pytest.raises(KeyError):
        manager.write({'sink.type': 'missing'}, [])


def test_run_pipeline_with_io_requires_sink_inputs():
    manager = IOManager()
    manager.register_sink('demo', lambda _meta, _rows: 0)
    spec = (
        pipeline('etl')
        .steps(load_step(name='load', sink={'sink.type': 'demo'}))
        .build()
    )
    with pytest.raises(ValueError):
        run_pipeline_with_io(spec, manager)
