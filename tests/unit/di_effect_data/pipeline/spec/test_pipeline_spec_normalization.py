"""Tests for pipeline spec normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timedelta
from typing import List
from typing import Tuple
from typing import Type

# ============================================================================
# Tests
# ============================================================================


def test_infer_schedule_granularity_helpers() -> None:
    import di_effect_data.pipeline.spec.schedule as schedule_module

    assert schedule_module.infer_schedule_granularity('@hourly') == 'hour'
    assert schedule_module.infer_schedule_granularity('@daily') == 'day'
    assert schedule_module.infer_schedule_granularity('@weekly') == 'week'
    assert schedule_module.infer_schedule_granularity('@monthly') == 'month'
    assert schedule_module.infer_schedule_granularity('0 * * * *') == 'hour'
    assert schedule_module.infer_schedule_granularity('0 0 * * *') == 'day'
    assert schedule_module.infer_schedule_granularity('0 0 * * 1') == 'week'
    assert schedule_module.infer_schedule_granularity('0 0 1 * *') == 'month'
    assert schedule_module.infer_schedule_granularity('') is None
    assert schedule_module.infer_schedule_granularity('not a cron') is None


def test_infer_schedule_granularity_rejects_blank_schedule() -> None:
    import di_effect_data.pipeline.spec.schedule as schedule_module

    assert schedule_module.infer_schedule_granularity('   ') is None


def test_infer_schedule_granularity_from_fields_returns_none_when_unmatched() -> None:
    import di_effect_data.pipeline.spec.schedule as schedule_module

    assert schedule_module.infer_schedule_granularity_from_fields('0 1 1 1 1') is None


def test_infer_schedule_granularity_from_fields_branches() -> None:
    import di_effect_data.pipeline.spec.schedule as schedule_module

    assert schedule_module.infer_schedule_granularity_from_fields('0 0 * * 1') == 'week'
    assert schedule_module.infer_schedule_granularity_from_fields('0 0 1 * *') == 'month'
    assert schedule_module.infer_schedule_granularity_from_fields('0 0 * * *') == 'day'
    assert schedule_module.infer_schedule_granularity_from_fields('0 * * * *') == 'hour'


def test_infer_schedule_granularity_uses_croniter_when_available() -> None:
    import di_effect_data.pipeline.spec.schedule as schedule_module

    class _StubIterator:
        def __init__(self, base: datetime, delta: timedelta) -> None:
            self._current = base
            self._delta = delta

        def get_next(self, _kind: Type[datetime]) -> datetime:
            self._current = self._current + self._delta
            return self._current

    class _StubCroniterModule:
        def __init__(self, delta: timedelta) -> None:
            self._delta = delta
            self.calls: List[Tuple[str, datetime]] = []

        def croniter(self, schedule: str, base: datetime) -> _StubIterator:
            self.calls.append((schedule, base))
            return _StubIterator(base, self._delta)

    class _StubOptional:
        def __init__(self, module: _StubCroniterModule) -> None:
            self._module = module
            self.available = True

        def require(self, _feature: str = '') -> _StubCroniterModule:
            return self._module

    module = _StubCroniterModule(timedelta(hours=6))

    assert (
        schedule_module.infer_schedule_granularity(
            '0 */6 * * *',
            croniter_optional=_StubOptional(module),
        )
        == 'hour'
    )
    assert module.calls
    assert isinstance(module.calls[0][1], datetime)


def test_infer_schedule_granularity_with_croniter_require_error() -> None:
    import di_effect_data.pipeline.spec.schedule as schedule_module

    class _BadOptional:
        available = True

        def require(self, _feature: str = '') -> object:
            raise ValueError('boom')

    assert (
        schedule_module.infer_schedule_granularity_with_croniter(
            '0 * * * *',
            croniter_optional=_BadOptional(),
        )
        is None
    )


def test_infer_schedule_granularity_with_croniter_iterator_error() -> None:
    import di_effect_data.pipeline.spec.schedule as schedule_module

    class _BadCroniter:
        def croniter(self, _schedule: str, _base: datetime) -> object:
            raise RuntimeError('boom')

    class _Optional:
        available = True

        def require(self, _feature: str = '') -> _BadCroniter:
            return _BadCroniter()

    assert (
        schedule_module.infer_schedule_granularity_with_croniter(
            '0 * * * *',
            croniter_optional=_Optional(),
        )
        is None
    )


def test_granularity_from_seconds_ranges() -> None:
    import di_effect_data.pipeline.spec.schedule as schedule_module

    day = 24 * 60 * 60
    week = 7 * day
    month = 28 * day

    assert schedule_module._granularity_from_seconds(0) is None
    assert schedule_module._granularity_from_seconds(1) == 'hour'
    assert schedule_module._granularity_from_seconds(day) == 'day'
    assert schedule_module._granularity_from_seconds(week) == 'week'
    assert schedule_module._granularity_from_seconds(month) == 'month'


def test_infer_schedule_granularity_falls_back_without_croniter() -> None:
    import di_effect_data.pipeline.spec.schedule as schedule_module
    from di_effect_core.exceptions.resolution.optional import DependencyError

    class _MissingOptional:
        available = False

        def require(self, _feature: str = '') -> object:
            raise DependencyError('croniter missing')

    assert (
        schedule_module.infer_schedule_granularity(
            '0 0 * * *',
            croniter_optional=_MissingOptional(),
        )
        == 'day'
    )


def test_topological_order_includes_intermediate_edge_only_nodes() -> None:
    import di_effect_data.pipeline.spec.normalization as pipeline_module

    order = pipeline_module._topological_order(
        ('c', 'a'),
        (('a', 'b'), ('b', 'c')),
    )
    assert order == ('a', 'b', 'c')
