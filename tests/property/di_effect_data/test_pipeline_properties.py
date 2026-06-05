"""Property-based checks for pipeline behavior."""

# ============================================================================
# Imports
# ============================================================================

import pytest

# ============================================================================
# Test Data
# ============================================================================

pytestmark = pytest.mark.property

# ============================================================================
# Tests
# ============================================================================


def test_deterministic_edges_unique() -> None:
    import hypothesis.strategies as st
    from hypothesis import HealthCheck
    from hypothesis import given
    from hypothesis import settings

    from di_effect_data.pipeline.spec.core import PipelineSpec
    from tests._factories import step_spec_factory

    name_strategy = st.text(
        alphabet=st.characters(min_codepoint=97, max_codepoint=122),
        min_size=1,
        max_size=6,
    )

    @settings(suppress_health_check=[HealthCheck.too_slow])
    @given(
        st.lists(name_strategy, min_size=2, max_size=6, unique=True),
        st.lists(
            st.tuples(
                st.integers(min_value=0, max_value=5),
                st.integers(min_value=0, max_value=5),
            ),
            min_size=1,
            max_size=12,
        ),
    )
    def _check(step_names: object, edge_indexes: object) -> None:
        names = step_names[:]
        steps = [step_spec_factory(name=name) for name in names]
        edges = [(names[a], names[b]) for a, b in edge_indexes if a < len(names) and b < len(names)]
        if not edges:
            edges = [(names[0], names[1])]
        spec = PipelineSpec(name='prop', steps=steps, edges=edges)
        expected = tuple(sorted(set(edges)))
        assert spec.deterministic_edges() == expected

    _check()


def test_ordered_steps_respect_dependencies() -> None:
    import hypothesis.strategies as st
    from hypothesis import HealthCheck
    from hypothesis import given
    from hypothesis import settings

    from di_effect_data.pipeline.spec.core import PipelineSpec
    from tests._factories import step_spec_factory

    name_strategy = st.text(
        alphabet=st.characters(min_codepoint=97, max_codepoint=122),
        min_size=1,
        max_size=6,
    )

    @settings(suppress_health_check=[HealthCheck.too_slow])
    @given(
        st.lists(name_strategy, min_size=2, max_size=6, unique=True),
        st.lists(
            st.tuples(
                st.integers(min_value=0, max_value=5),
                st.integers(min_value=0, max_value=5),
            ),
            min_size=1,
            max_size=12,
        ),
    )
    def _check(step_names: object, edge_indexes: object) -> None:
        names = step_names[:]
        steps = [step_spec_factory(name=name) for name in names]
        edges = [
            (names[a], names[b])
            for a, b in edge_indexes
            if a < len(names) and b < len(names) and a < b
        ]
        if not edges:
            edges = [(names[0], names[1])]
        spec = PipelineSpec(name='prop', steps=steps, edges=edges)
        order = spec.ordered_step_names()
        index = {name: idx for idx, name in enumerate(order)}
        for upstream, downstream in edges:
            assert index[upstream] < index[downstream]
        assert tuple(step.name for step in spec.ordered_steps()) == order

    _check()


def test_validation_reports_unknown_edges() -> None:
    import hypothesis.strategies as st
    from hypothesis import assume
    from hypothesis import given

    from di_effect_data.pipeline.spec.core import PipelineSpec
    from tests._factories import step_spec_factory

    name_strategy = st.text(
        alphabet=st.characters(min_codepoint=97, max_codepoint=122),
        min_size=1,
        max_size=6,
    )

    @given(st.lists(name_strategy, min_size=1, max_size=6, unique=True), name_strategy)
    def _check(step_names: object, extra_name: str) -> None:
        assume(extra_name not in step_names)
        steps = [step_spec_factory(name=name) for name in step_names]
        edges = [(step_names[0], extra_name)]
        spec = PipelineSpec(name='prop', steps=steps, edges=edges)
        issues = spec.validate(strict=True)
        assert any('edge references unknown step' in issue.message for issue in issues)

    _check()


def test_validation_detects_cycle() -> None:
    import hypothesis.strategies as st
    from hypothesis import given

    from di_effect_data.pipeline.spec.core import PipelineSpec
    from tests._factories import step_spec_factory

    step_names_strategy = st.lists(
        st.integers(min_value=0, max_value=999),
        min_size=2,
        max_size=6,
        unique=True,
    ).map(lambda indexes: tuple(f'step_{index}' for index in indexes))

    @given(step_names_strategy)
    def _check(step_names: object) -> None:
        steps = [step_spec_factory(name=name) for name in step_names]
        first, second = step_names[0], step_names[1]
        spec = PipelineSpec(name='prop', steps=steps, edges=[(first, second), (second, first)])
        issues = spec.validate(strict=True)
        assert any('cycle' in issue.message for issue in issues)

    _check()


def test_run_context_resolution_property() -> None:
    import hypothesis.strategies as st
    from hypothesis import given

    from di_effect_data.pipeline.spec.core import PipelineSpec
    from tests._factories import run_context_factory
    from tests._factories import step_spec_factory

    @given(st.booleans())
    def _check(step_has_context: bool) -> None:
        pipeline_ctx = run_context_factory(run_id='run_pipeline')
        step_ctx = run_context_factory(run_id='run_step')
        step = step_spec_factory(name='step', run_context=step_ctx if step_has_context else None)
        spec = PipelineSpec(
            name='prop',
            steps=[step],
            run_context=pipeline_ctx,
        )
        resolved = spec.run_context_for_step(step)
        assert resolved.run_id == ('run_step' if step_has_context else 'run_pipeline')

    _check()


def test_metadata_precedence_property() -> None:
    from hypothesis import given
    from hypothesis import strategies as st

    from di_effect_data.pipeline.spec.core import PipelineSpec
    from tests._factories import step_spec_factory

    @given(
        st.text(min_size=1, max_size=12),
        st.text(min_size=1, max_size=12),
    )
    def _check(pipeline_value: str, step_value: str) -> None:
        step = step_spec_factory(name='step', metadata={'catalog.name': step_value})
        spec = PipelineSpec(
            name='prop',
            steps=[step],
            metadata={'catalog.name': pipeline_value, 'quality.profile': 'standard'},
        )
        merged = spec.metadata_for_step(step)
        assert merged['catalog.name'] == step_value
        assert merged['quality.profile'] == 'standard'

    _check()


def test_granularity_from_seconds_bounds() -> None:
    from hypothesis import given
    from hypothesis import strategies as st

    import di_effect_data.pipeline.spec.schedule as schedule_module

    @given(st.floats(allow_nan=False, allow_infinity=False, min_value=-100000, max_value=1000000))
    def _check(value: float) -> None:
        result = schedule_module._granularity_from_seconds(value)
        if value <= 0:
            assert result is None
        else:
            assert result in ('hour', 'day', 'week', 'month')

    _check()


def test_infer_schedule_granularity_from_fields_invariants() -> None:
    import hypothesis.strategies as st
    from hypothesis import HealthCheck
    from hypothesis import given
    from hypothesis import settings

    import di_effect_data.pipeline.spec.schedule as schedule_module

    token = st.sampled_from(['*', '1', '2', '10'])

    @settings(suppress_health_check=[HealthCheck.too_slow])
    @given(token, token, token, token)
    def _check(hour: str, day: str, month: str, dow: str) -> None:
        schedule = f'0 {hour} {day} {month} {dow}'
        result = schedule_module.infer_schedule_granularity_from_fields(schedule)
        expected = None
        if dow != '*' and day == '*':
            expected = 'week'
        elif day != '*' and month == '*':
            expected = 'month'
        elif hour != '*' and day == '*' and dow == '*':
            expected = 'day'
        elif hour == '*' and day == '*' and dow == '*':
            expected = 'hour'
        assert result == expected

    _check()
