"""Tests for pipeline DSL."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.computation.core import Computation
from di_effect_core.markers.injection import Inject
from di_effect_core.markers.injection import Param
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success
from di_effect_core.runtime.effect import Effect
from di_effect_data.metadata_keys import DDB_DATABASE
from di_effect_data.metadata_keys import DDB_PARAMS
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.metadata_keys import SQL_PARAMS
from di_effect_data.metadata_registry.constants import LEVEL_ERROR
from di_effect_data.metadata_registry.constants import LEVEL_WARNING
from di_effect_data.pipeline.builder import PipelineBuilder
from di_effect_data.pipeline.plan import compile_pipeline
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.plan import run_pipeline_locally
from di_effect_data.pipeline.plan import validate_spec
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.pipeline.steps import dolphindb_step
from di_effect_data.pipeline.steps import extract_step
from di_effect_data.pipeline.steps import load_step
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import sql_step
from di_effect_data.pipeline.steps import step

SQL_RESOURCE_URI = 'res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1'
DDB_RESOURCE_URI = 'res://di-effect/examples/ddb/examples/orders/derive_orders@v1'

# ============================================================================
# Helpers
# ============================================================================


def _step_a() -> Result[Exception, int]:
    """Return step a."""
    return Result.success(1)


class _Svc:
    pass


def _step_b(svc: Inject[_Svc], value: Param[int]) -> Result[Exception, int]:
    """Return step b."""
    _ = svc
    return Result.success(value + 1)


def _step_c(value: Param[int]) -> Result[Exception, int]:
    """Return step c."""
    return Result.success(value + 1)


# ============================================================================
# Tests
# ============================================================================


def test_step_spec_requires_callable():
    with pytest.raises(TypeError):
        StepSpec(name='bad', fn=123)


def test_pipeline_validation_duplicates_and_unknown_edges():
    step_a = StepSpec(name='a', fn=_step_a)
    step_b = StepSpec(name='a', fn=_step_b)
    spec = PipelineSpec(name='pipe', steps=[step_a, step_b], edges=[('a', 'missing')])
    issues = spec.validate()
    messages = [issue.message for issue in issues]
    assert any('duplicate step name' in msg for msg in messages)
    assert any('edge references unknown step' in msg for msg in messages)


def test_pipeline_validation_redundant_edges():
    @step(outputs=('raw',))
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step(inputs=('raw',))
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = PipelineSpec(
        name='pipe',
        steps=[extract.__di_effect_step_spec__, load.__di_effect_step_spec__],
        edges=[('extract', 'load')],
    )
    issues = spec.validate(strict=False)
    assert any(issue.key == 'edges.redundant' and issue.level == LEVEL_WARNING for issue in issues)

    issues = spec.validate(strict=True)
    assert any(issue.key == 'edges.redundant' and issue.level == LEVEL_ERROR for issue in issues)


def test_pipeline_validation_schedule_and_partition_conflicts():
    step_a = StepSpec(name='a', fn=_step_a)
    spec = PipelineSpec(
        name='pipe',
        steps=[step_a],
        schedule='@daily',
        metadata={
            'trigger.type': 'event',
            'trigger.source': 'dataset',
            'trigger.event': 'orders',
        },
    )
    issues = spec.validate(strict=False)
    assert any('schedule conflicts' in issue.message for issue in issues)
    assert any(issue.level == 'warning' for issue in issues)

    issues = spec.validate(strict=True)
    assert any('schedule conflicts' in issue.message for issue in issues)
    assert any(issue.level == 'error' for issue in issues)

    spec = PipelineSpec(
        name='pipe',
        steps=[step_a],
        schedule='@daily',
        metadata={'partition.granularity': 'hour'},
    )
    issues = spec.validate(strict=True)
    assert any('partition.granularity' in issue.message for issue in issues)

    spec = PipelineSpec(
        name='pipe',
        steps=[step_a],
        schedule='@daily',
        metadata={'partition.granularity': 'day'},
    )
    issues = spec.validate(strict=True)
    assert not any(issue.key == 'partition.granularity' for issue in issues)


def test_pipeline_requires_run_context_when_flagged(run_context_factory):
    step_a = StepSpec(name='a', fn=_step_a)
    spec = PipelineSpec(
        name='pipe',
        steps=[step_a],
        metadata={'run.context.required': True},
    )
    issues = spec.validate(strict=True)
    assert any(issue.key == 'run_context' and issue.level == LEVEL_ERROR for issue in issues)

    spec = PipelineSpec(
        name='pipe',
        steps=[step_a],
        metadata={'run.context.required': True},
        run_context=run_context_factory(),
    )
    issues = spec.validate(strict=True)
    assert not any(issue.key == 'run_context' for issue in issues)


def test_pipeline_require_run_context_helper(run_context_factory):
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    spec = pipeline('pipe', require_run_context=True).steps(extract).build()
    issues = spec.validate(strict=True)
    assert any(issue.key == 'run_context' and issue.level == LEVEL_ERROR for issue in issues)

    spec = (
        pipeline('pipe')
        .require_run_context()
        .run_context(run_context_factory())
        .steps(extract)
        .build()
    )
    issues = spec.validate(strict=True)
    assert not any(issue.key == 'run_context' for issue in issues)


def test_infer_schedule_granularity_helpers():
    import di_effect_data.pipeline.spec.helpers as pipeline_module

    assert pipeline_module._infer_schedule_granularity('@hourly') == 'hour'
    assert pipeline_module._infer_schedule_granularity('@daily') == 'day'
    assert pipeline_module._infer_schedule_granularity('@weekly') == 'week'
    assert pipeline_module._infer_schedule_granularity('@monthly') == 'month'
    assert pipeline_module._infer_schedule_granularity('0 * * * *') == 'hour'
    assert pipeline_module._infer_schedule_granularity('0 0 * * *') == 'day'
    assert pipeline_module._infer_schedule_granularity('0 0 * * 1') == 'week'
    assert pipeline_module._infer_schedule_granularity('0 0 1 * *') == 'month'
    assert pipeline_module._infer_schedule_granularity('') is None
    assert pipeline_module._infer_schedule_granularity('not a cron') is None


def test_infer_schedule_granularity_rejects_blank_schedule():
    import di_effect_data.pipeline.spec.helpers as pipeline_module

    assert pipeline_module._infer_schedule_granularity('   ') is None


def test_infer_schedule_granularity_from_fields_returns_none_when_unmatched():
    import di_effect_data.pipeline.spec.helpers as pipeline_module

    assert pipeline_module._infer_schedule_granularity_from_fields('0 1 1 1 1') is None


def test_infer_schedule_granularity_from_fields_branches():
    import di_effect_data.pipeline.spec.helpers as pipeline_module

    assert pipeline_module._infer_schedule_granularity_from_fields('0 0 * * 1') == 'week'
    assert pipeline_module._infer_schedule_granularity_from_fields('0 0 1 * *') == 'month'
    assert pipeline_module._infer_schedule_granularity_from_fields('0 0 * * *') == 'day'
    assert pipeline_module._infer_schedule_granularity_from_fields('0 * * * *') == 'hour'


def test_infer_schedule_granularity_uses_croniter_when_available(monkeypatch):
    from datetime import datetime
    from datetime import timedelta

    import di_effect_data.pipeline.spec.helpers as pipeline_module

    class _StubIterator:
        def __init__(self, base, delta):
            self._current = base
            self._delta = delta

        def get_next(self, _kind):
            self._current = self._current + self._delta
            return self._current

    class _StubCroniterModule:
        def __init__(self, delta):
            self._delta = delta
            self.calls = []

        def croniter(self, schedule, base):
            self.calls.append((schedule, base))
            return _StubIterator(base, self._delta)

    class _StubOptional:
        def __init__(self, module):
            self._module = module
            self.available = True

        def require(self, _feature=''):
            return self._module

    module = _StubCroniterModule(timedelta(hours=6))
    monkeypatch.setattr(pipeline_module, '_CRONITER', _StubOptional(module))

    assert pipeline_module._infer_schedule_granularity('0 */6 * * *') == 'hour'
    assert module.calls
    assert isinstance(module.calls[0][1], datetime)


def test_infer_schedule_granularity_with_croniter_require_error(monkeypatch):
    import di_effect_data.pipeline.spec.helpers as pipeline_module

    class _BadOptional:
        available = True

        def require(self, _feature=''):
            raise ValueError('boom')

    monkeypatch.setattr(pipeline_module, '_CRONITER', _BadOptional())
    assert pipeline_module._infer_schedule_granularity_with_croniter('0 * * * *') is None


def test_infer_schedule_granularity_with_croniter_iterator_error(monkeypatch):
    import di_effect_data.pipeline.spec.helpers as pipeline_module

    class _BadCroniter:
        def croniter(self, _schedule, _base):
            raise RuntimeError('boom')

    class _Optional:
        available = True

        def require(self, _feature=''):
            return _BadCroniter()

    monkeypatch.setattr(pipeline_module, '_CRONITER', _Optional())
    assert pipeline_module._infer_schedule_granularity_with_croniter('0 * * * *') is None


def test_granularity_from_seconds_ranges():
    import di_effect_data.pipeline.spec.helpers as pipeline_module

    day = 24 * 60 * 60
    week = 7 * day
    month = 28 * day

    assert pipeline_module._granularity_from_seconds(0) is None
    assert pipeline_module._granularity_from_seconds(1) == 'hour'
    assert pipeline_module._granularity_from_seconds(day) == 'day'
    assert pipeline_module._granularity_from_seconds(week) == 'week'
    assert pipeline_module._granularity_from_seconds(month) == 'month'


def test_infer_schedule_granularity_falls_back_without_croniter(monkeypatch):
    import di_effect_data.pipeline.spec.helpers as pipeline_module
    from di_effect_core.exceptions.optional import DependencyError

    class _MissingOptional:
        available = False

        def require(self, _feature=''):
            raise DependencyError('croniter missing')

    monkeypatch.setattr(pipeline_module, '_CRONITER', _MissingOptional())
    assert pipeline_module._infer_schedule_granularity('0 0 * * *') == 'day'


def test_pipeline_cycle_detection():
    step_a = StepSpec(name='a', fn=_step_a)
    step_b = StepSpec(name='b', fn=_step_b)
    spec = PipelineSpec(name='pipe', steps=[step_a, step_b], edges=[('a', 'b'), ('b', 'a')])
    issues = spec.validate()
    assert any('cycle' in issue.message for issue in issues)


def test_pipeline_ordering_is_deterministic():
    step_a = StepSpec(name='a', fn=_step_a)
    step_b = StepSpec(name='b', fn=_step_b)
    step_c = StepSpec(name='c', fn=_step_c)
    spec = PipelineSpec(
        name='pipe',
        steps=[step_c, step_b, step_a],
        edges=[('a', 'c'), ('b', 'c')],
    )
    assert spec.ordered_step_names() == ('a', 'b', 'c')


def test_compile_pipeline_builds_computations():
    step_a = StepSpec(name='a', fn=_step_a)
    step_b = StepSpec(name='b', fn=_step_b)
    spec = PipelineSpec(name='pipe', steps=[step_a, step_b], edges=[('a', 'b')])
    plan = compile_pipeline(spec)
    assert isinstance(plan.computations['a'], Computation)
    assert plan.order == ('a', 'b')


def test_step_infers_deps():
    spec = StepSpec(name='b', fn=_step_b)
    assert 'svc' in spec.deps
    assert 'value' not in spec.deps


def test_step_decorator_attaches_spec():
    @step(retries=2, timeout_s=10, tags=('etl',))
    def extract(svc: Inject[_Svc]) -> Result[Exception, int]:
        _ = svc
        return Result.success(1)

    spec = extract.__di_effect_step_spec__
    assert isinstance(spec, StepSpec)
    assert spec.retries == 2
    assert spec.timeout_s == 10
    assert spec.tags == ('etl',)


def test_pipeline_builder_defaults_and_edges():
    @step
    def extract(svc: Inject[_Svc]) -> Result[Exception, int]:
        _ = svc
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    builder = pipeline('etl').steps(extract, load).retries(1).timeout_s(5).tags('daily')
    assert isinstance(builder, PipelineBuilder)
    spec = builder.build()
    assert spec.tags == ('daily',)
    assert spec.schedule is None
    assert spec.edges == (('extract', 'load'),)
    assert spec.steps[0].retries == 1
    assert spec.steps[0].timeout_s == 5


def test_pipeline_builder_builds_spec():
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = pipeline('simple').steps(extract, load).metadata({'catalog.name': 'orders'}).build()
    assert spec.name == 'simple'
    assert spec.edges == (('extract', 'load'),)
    assert spec.metadata['catalog.name'] == 'orders'


def test_pipeline_builder_applies_options():
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = (
        pipeline('options')
        .steps(extract, load)
        .schedule('@daily')
        .tags('etl', 'daily')
        .retries(1)
        .timeout_s(30)
        .mode('batch')
        .owner('data')
        .build()
    )
    assert spec.schedule == '@daily'
    assert spec.tags == ('etl', 'daily')
    assert spec.mode == 'batch'
    assert spec.owner == 'data'
    assert spec.steps[0].retries == 1
    assert spec.steps[0].timeout_s == 30


def test_step_spec_validation_errors():
    with pytest.raises(ValueError):
        StepSpec(name='', fn=_step_a)
    with pytest.raises(ValueError):
        StepSpec(name='a', fn=_step_a, retries=-1)
    with pytest.raises(ValueError):
        StepSpec(name='a', fn=_step_a, timeout_s=0)
    with pytest.raises(ValueError):
        StepSpec(name='a', fn=_step_a, inputs=[''])
    with pytest.raises(ValueError):
        StepSpec(name='a', fn=_step_a, outputs=[1])  # type: ignore[list-item]
    with pytest.raises(ValueError):
        StepSpec(name='a', fn=_step_a, tags=[''])
    with pytest.raises(ValueError):
        StepSpec(name='a', fn=_step_a, deps={'': _Svc})
    with pytest.raises(ValueError):
        StepSpec(name='a', fn=_step_a, deps={' bad ': _Svc})


def test_pipeline_spec_validation_errors():
    with pytest.raises(ValueError):
        PipelineSpec(name='', steps=[])
    with pytest.raises(ValueError):
        PipelineSpec(name='pipe', steps=[], mode='')
    with pytest.raises(ValueError):
        PipelineSpec(name='pipe', steps=[], tags=[''])
    with pytest.raises(ValueError):
        PipelineSpec(name='pipe', steps=[], edges=[('a',)])


def test_pipeline_spec_helpers_and_metadata_for_step():
    step_a = StepSpec(name='a', fn=_step_a, metadata={'cache.ttl_s': 30})
    step_b = StepSpec(name='b', fn=_step_b, metadata={'quality.checks': ['row_count']})
    spec = PipelineSpec(
        name='pipe',
        steps=[step_a, step_b],
        edges=[('a', 'b')],
        metadata={'catalog.name': 'orders'},
    )
    assert spec.step('a') is step_a
    assert spec.ordered_steps() == (step_a, step_b)
    merged = spec.metadata_for_step(
        step_b,
        defaults={'quality.checks': ['schema'], 'catalog.name': 'default'},
    )
    assert merged['quality.checks'] == ['row_count']
    assert merged['catalog.name'] == 'orders'


def test_pipeline_deterministic_edges_dedupes():
    step_a = StepSpec(name='a', fn=_step_a)
    step_b = StepSpec(name='b', fn=_step_b)
    spec = PipelineSpec(name='pipe', steps=[step_a, step_b], edges=[('a', 'b'), ('a', 'b')])
    assert spec.deterministic_edges() == (('a', 'b'),)


def test_pipeline_step_metadata_issues_are_wrapped():
    step_a = StepSpec(name='a', fn=_step_a, metadata={'BadKey': True})
    spec = PipelineSpec(name='pipe', steps=[step_a], edges=[])
    issues = spec.validate()
    messages = [issue.message for issue in issues]
    assert any("step 'a'" in msg for msg in messages)


def test_pipeline_assert_valid_raises_on_errors():
    step_a = StepSpec(name='a', fn=_step_a)
    step_b = StepSpec(name='a', fn=_step_b)
    spec = PipelineSpec(name='pipe', steps=[step_a, step_b], edges=[('a', 'missing')])
    with pytest.raises(ValueError):
        spec.assert_valid()


def test_pipeline_plan_orders_steps():
    step_a = StepSpec(name='a', fn=_step_a)
    step_b = StepSpec(name='b', fn=_step_b)
    spec = PipelineSpec(name='pipe', steps=[step_a, step_b], edges=[('a', 'b')])
    plan = compile_pipeline(spec)
    assert plan.ordered_steps() == (step_a, step_b)


def test_pipeline_builder_edges_and_metadata():
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value + 1)

    builder = (
        pipeline('etl')
        .steps(StepSpec(name='extract', fn=extract), load)
        .edges(('extract', 'load'))
        .connect('extract', 'load')
        .schedule('daily')
        .mode('batch')
        .owner('data')
        .tags('daily', 'etl')
        .metadata({'catalog.name': 'orders'})
    )
    spec = builder.build()
    assert spec.schedule == 'daily'
    assert spec.owner == 'data'
    assert ('extract', 'load') in spec.edges
    assert spec.metadata['catalog.name'] == 'orders'


def test_pipeline_builder_fanout_edges():
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def transform(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value + 1)

    @step
    def load_a(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    @step
    def load_b(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    builder = (
        pipeline('etl')
        .steps(extract, transform, load_a, load_b)
        .connect('extract', 'transform')
        .fanout('transform', 'load_a', 'load_b')
    )
    spec = builder.build()
    assert ('extract', 'transform') in spec.edges
    assert ('transform', 'load_a') in spec.edges
    assert ('transform', 'load_b') in spec.edges


def test_pipeline_builder_fanout_requires_downstreams():
    builder = pipeline('etl')
    with pytest.raises(ValueError):
        builder.fanout('upstream')


def test_pipeline_builder_edges_accept_step_refs():
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = pipeline('edges').edges((extract, load)).build()
    assert spec.edges == (('extract', 'load'),)
    assert {step.name for step in spec.steps} == {'extract', 'load'}


def test_pipeline_builder_connect_accepts_step_refs():
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = pipeline('connect').connect(extract, load).build()
    assert spec.edges == (('extract', 'load'),)
    assert {step.name for step in spec.steps} == {'extract', 'load'}


def test_pipeline_builder_infers_edges_from_io():
    @step(outputs=('raw',))
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step(inputs=('raw',))
    def transform(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value + 1)

    spec = pipeline('infer').steps(extract, transform).build()
    assert spec.edges == (('extract', 'transform'),)


def test_pipeline_spec_infers_edges_from_io():
    @step(outputs=('raw',))
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step(inputs=('raw',))
    def transform(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value + 1)

    spec = PipelineSpec(
        name='infer', steps=[extract.__di_effect_step_spec__, transform.__di_effect_step_spec__]
    )
    assert spec.edges == (('extract', 'transform'),)


def test_pipeline_spec_auto_chains_without_edges_or_io():
    @step
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = PipelineSpec(
        name='auto', steps=[extract.__di_effect_step_spec__, load.__di_effect_step_spec__]
    )
    assert spec.edges == (('extract', 'load'),)


def test_pipeline_builder_merges_explicit_edges_with_inferred():
    @step(outputs=('raw',))
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step(inputs=('raw',), outputs=('clean',))
    def transform(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    @step(inputs=('clean',))
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = pipeline('merge').steps(extract, transform, load).connect(extract, load).build()
    assert ('extract', 'transform') in spec.edges
    assert ('transform', 'load') in spec.edges
    assert ('extract', 'load') in spec.edges


def test_pipeline_spec_merges_explicit_edges_with_inferred():
    @step(outputs=('raw',))
    def extract() -> Result[Exception, int]:
        return Result.success(1)

    @step(inputs=('raw',), outputs=('clean',))
    def transform(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    @step(inputs=('clean',))
    def load(value: Param[int]) -> Result[Exception, int]:
        return Result.success(value)

    spec = PipelineSpec(
        name='merge',
        steps=[
            extract.__di_effect_step_spec__,
            transform.__di_effect_step_spec__,
            load.__di_effect_step_spec__,
        ],
        edges=[('extract', 'load')],
    )
    assert ('extract', 'transform') in spec.edges
    assert ('transform', 'load') in spec.edges
    assert ('extract', 'load') in spec.edges


def test_pipeline_builder_resolves_plain_callable():
    def plain() -> Result[Exception, int]:
        return Result.success(1)

    spec = pipeline('plain').steps(plain).build()
    assert spec.steps[0].name == 'plain'


def test_pipeline_builder_accepts_computation():
    def compute() -> Result[Exception, int]:
        return Result.success(1)

    comp = Computation.from_function(compute, strict=False)
    spec = pipeline('comp').steps(comp).build()
    assert spec.steps[0].name == 'compute'
    assert spec.steps[0].fn is comp


def test_pipeline_builder_accepts_effect():
    def effect_run(_ctx) -> Result[Exception, int]:
        return Result.success(1)

    effect = Effect(effect_run)
    spec = pipeline('effect').steps(effect).build()
    assert spec.steps[0].name == 'effect_run'
    assert spec.steps[0].fn is effect


def test_pipeline_builder_retries_and_timeout_validation():
    builder = pipeline('etl')
    with pytest.raises(ValueError):
        builder.retries(-1)
    with pytest.raises(ValueError):
        builder.timeout_s(0)


def test_step_resolver_rejects_invalid_step():
    builder = pipeline('etl')
    with pytest.raises(TypeError):
        builder.steps(123)  # type: ignore[arg-type]


def test_run_pipeline_locally_returns_results():
    @step
    def first() -> Result[Exception, int]:
        return Result.success(1)

    spec = pipeline('simple').steps(first).build()
    order = validate_spec(spec)
    assert order == ('first',)
    results = run_pipeline_locally(spec)
    assert isinstance(results['first'], Success)
    assert results['first'].unwrap() == 1


def test_export_mermaid_is_deterministic():
    step_a = StepSpec(name='a', fn=_step_a)
    step_b = StepSpec(name='b', fn=_step_b)
    spec = PipelineSpec(name='pipe', steps=[step_b, step_a], edges=[('a', 'b')])
    diagram = export_mermaid(spec)
    assert diagram.splitlines()[0] == 'flowchart TD'
    assert 'a --> b' in diagram


def test_extract_step_maps_source_aliases():
    step_spec = extract_step(
        name='extract_orders',
        source={'type': 'file', 'path': '/tmp/orders.csv', 'format': 'csv'},
        outputs=('orders',),
    )
    assert step_spec.metadata['source.type'] == 'file'
    assert step_spec.metadata['source.path'] == '/tmp/orders.csv'
    assert step_spec.metadata['source.format'] == 'csv'
    assert step_spec.outputs == ('orders',)


def test_extract_step_maps_params_alias():
    step_spec = extract_step(
        name='extract_orders',
        source={
            'type': 'file',
            'path': '/tmp/orders.csv',
            'format': 'csv',
            'params': {'infer_types': True},
        },
    )
    assert step_spec.metadata['source.params'] == {'infer_types': True}


def test_extract_step_maps_pk_alias():
    step_spec = extract_step(
        name='extract_binlog',
        source={'type': 'binlog', 'pk': {'orders': 'order_id'}},
    )
    assert step_spec.metadata['source.pk'] == {'orders': 'order_id'}


def test_extract_step_prefers_prefixed_keys():
    step_spec = extract_step(
        name='extract_orders',
        source={
            'type': 'file',
            'source.type': 's3',
            'source.uri': 's3://raw/orders',
            'format': 'parquet',
        },
    )
    assert step_spec.metadata['source.type'] == 's3'
    assert step_spec.metadata['source.uri'] == 's3://raw/orders'
    assert step_spec.metadata['source.format'] == 'parquet'


def test_load_step_maps_sink_aliases():
    step_spec = load_step(
        name='load_orders',
        sink={
            'type': 'duckdb',
            'database': '/data/warehouse.duckdb',
            'table': 'orders',
            'mode': 'append',
        },
        inputs=('orders',),
    )
    assert step_spec.metadata['sink.type'] == 'duckdb'
    assert step_spec.metadata['sink.database'] == '/data/warehouse.duckdb'
    assert step_spec.metadata['sink.table'] == 'orders'
    assert step_spec.metadata['sink.mode'] == 'append'
    assert step_spec.inputs == ('orders',)


def test_load_step_maps_params_alias():
    step_spec = load_step(
        name='load_orders',
        sink={
            'type': 'duckdb',
            'table': 'orders',
            'params': {'database': '/data/warehouse.duckdb'},
        },
        inputs=('orders',),
    )
    assert step_spec.metadata['sink.params'] == {'database': '/data/warehouse.duckdb'}


def test_sql_step_populates_metadata_and_keeps_override():
    step_spec = sql_step(
        name='extract_orders',
        resource_uri=SQL_RESOURCE_URI,
        dialect='postgres',
        outputs=('orders',),
        metadata={SQL_MODE: 'execute'},
    )
    assert step_spec.metadata[RESOURCE_URI] == SQL_RESOURCE_URI
    assert step_spec.metadata[RESOURCE_TYPE] == 'sql'
    assert step_spec.metadata[SQL_DIALECT] == 'postgres'
    assert step_spec.metadata[SQL_MODE] == 'execute'


def test_sql_step_accepts_mode_param():
    step_spec = sql_step(
        name='merge_orders',
        resource_uri='res://di-effect/examples/sql/postgres/examples/orders/merge_orders@v1',
        dialect='postgres',
        mode='execute',
    )
    assert step_spec.metadata[SQL_MODE] == 'execute'


def test_dolphindb_step_sets_metadata():
    step_spec = dolphindb_step(
        name='derive_orders',
        resource_uri=DDB_RESOURCE_URI,
        database='dfs://dwd',
        target_table='orders_detail',
        params={'src_table': 'orders'},
    )
    assert step_spec.metadata[RESOURCE_URI] == DDB_RESOURCE_URI
    assert step_spec.metadata[RESOURCE_TYPE] == 'ddb'
    assert step_spec.metadata[DDB_DATABASE] == 'dfs://dwd'
    assert step_spec.metadata[DDB_TARGET_TABLE] == 'orders_detail'
    assert step_spec.metadata[DDB_PARAMS] == {'src_table': 'orders'}


def test_noop_step_returns_none():
    from di_effect_data.pipeline.steps import _noop_step

    assert _noop_step() is None


def test_extract_step_rejects_non_mapping():
    with pytest.raises(TypeError):
        extract_step(name='bad', source=['nope'])  # type: ignore[arg-type]


def test_load_step_rejects_non_mapping():
    with pytest.raises(TypeError):
        load_step(name='bad', sink=['nope'])  # type: ignore[arg-type]


def test_sql_step_rejects_invalid_params():
    with pytest.raises(TypeError):
        sql_step(  # type: ignore[arg-type]
            name='bad',
            resource_uri=SQL_RESOURCE_URI,
            dialect='postgres',
            params=['nope'],
        )


def test_sql_step_sets_params_metadata():
    step_spec = sql_step(
        name='extract_orders',
        resource_uri=SQL_RESOURCE_URI,
        dialect='postgres',
        params={'limit': 10},
    )
    assert step_spec.metadata[SQL_PARAMS] == {'limit': 10}


def test_dolphindb_step_rejects_invalid_params():
    with pytest.raises(TypeError):
        dolphindb_step(
            name='bad',
            resource_uri=DDB_RESOURCE_URI,
            params=['nope'],  # type: ignore[arg-type]
        )


def test_extract_step_keeps_unknown_keys():
    step_spec = extract_step(
        name='extract_misc',
        source={'custom.key': 1},
    )
    assert step_spec.metadata['custom.key'] == 1


def test_extract_step_skips_alias_when_prefixed_present():
    step_spec = extract_step(
        name='extract_orders',
        source={'source.type': 's3', 'type': 'file'},
    )
    assert step_spec.metadata['source.type'] == 's3'
    assert 'type' not in step_spec.metadata


def test_dolphindb_step_optional_fields_absent():
    step_spec = dolphindb_step(
        name='derive_orders',
        resource_uri=DDB_RESOURCE_URI,
    )
    assert step_spec.metadata[RESOURCE_URI] == DDB_RESOURCE_URI
    assert step_spec.metadata[RESOURCE_TYPE] == 'ddb'
    assert DDB_DATABASE not in step_spec.metadata
    assert DDB_TARGET_TABLE not in step_spec.metadata
    assert DDB_PARAMS not in step_spec.metadata
