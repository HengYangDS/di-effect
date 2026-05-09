"""Tests for event payload builders."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.events.constants import SEVERITY_ERROR
from di_effect_core.events.constants import SEVERITY_INFO
from di_effect_core.events.payloads import computation_event
from di_effect_core.events.payloads import dependency_event
from di_effect_core.events.payloads import optional_event
from di_effect_core.events.payloads import plan_cache_event
from di_effect_core.events.payloads import plan_event
from di_effect_core.events.payloads import scope_event

# ============================================================================
# Private Helpers
# ============================================================================


class _Error(Exception):
    code = 'E-1'


class _Plan:
    def __init__(self) -> None:
        self.plan_id = 'plan-1'
        self.computation = object()
        self.dependencies = ['a']
        self.precompiled = ['b']
        self.lazy = ['c']
        self.dynamic = ['d']


# ============================================================================
# Tests
# ============================================================================


def test_dependency_event_payload_and_error_code() -> None:
    ctx = {'path': ['a'], 'backend.map': 'immutables'}
    event = dependency_event(
        'di.resolve.error',
        int,
        'request',
        ctx,
        duration_ms=1.2,
        error=_Error('boom'),
    )
    assert event.severity == SEVERITY_ERROR
    payload = event.payload
    assert payload['path'] == ['a']
    assert payload['duration_ms'] == 1.2
    assert payload['error_code'] == 'E-1'


def test_dependency_event_payload_without_error() -> None:
    ctx = {'path': (), 'backend.map': 'immutables'}
    event = dependency_event('di.resolve.start', int, 'request', ctx)
    assert event.severity == SEVERITY_INFO
    assert event.payload['path'] == []
    assert 'error' not in event.payload


def test_computation_event_payload() -> None:
    event = computation_event('di.computation.start', object(), {}, duration_ms=2.5)
    assert event.severity == SEVERITY_INFO
    assert event.payload['duration_ms'] == 2.5


def test_plan_event_payload_and_error_code() -> None:
    plan = _Plan()
    event = plan_event('di.plan.run', plan, {}, duration_ms=3.0, error=_Error('boom'))
    assert event.severity == SEVERITY_ERROR
    payload = event.payload
    assert payload['plan_id'] == 'plan-1'
    assert payload['dependency_count'] == 1
    assert payload['precompiled_count'] == 1
    assert payload['lazy_count'] == 1
    assert payload['dynamic_count'] == 1
    assert payload['error_code'] == 'E-1'


def test_plan_event_payload_without_error() -> None:
    plan = _Plan()
    event = plan_event('di.plan.run', plan, {}, duration_ms=0.5)
    assert event.severity == SEVERITY_INFO
    assert event.payload['duration_ms'] == 0.5
    assert 'error' not in event.payload


def test_plan_event_payload_without_duration() -> None:
    plan = _Plan()
    event = plan_event('di.plan.run', plan, {})
    assert event.severity == SEVERITY_INFO
    assert 'duration_ms' not in event.payload


def test_plan_cache_event_payload() -> None:
    event = plan_cache_event(
        'di.plan.prune',
        {},
        removed=1,
        remaining=2,
        mode='valid',
        plan_ids=['p1'],
        reason='manual',
    )
    assert event.payload['plan_ids'] == ['p1']
    assert event.payload['reason'] == 'manual'


def test_plan_cache_event_payload_defaults() -> None:
    event = plan_cache_event('di.plan.prune', {}, removed=0, remaining=1, mode='valid')
    assert 'plan_ids' not in event.payload
    assert 'reason' not in event.payload


def test_scope_event_payload() -> None:
    event = scope_event(
        'di.scope.enter',
        'request',
        {},
        bindings={'a': 1},
        stats={'count': 2},
    )
    payload = event.payload
    assert payload['bindings'] == ['a']
    assert payload['stats']['count'] == 2


def test_scope_event_payload_without_optional_fields() -> None:
    event = scope_event('di.scope.enter', 'request', {})
    assert event.payload['scope'] == 'request'
    assert 'bindings' not in event.payload
    assert 'stats' not in event.payload


def test_optional_event_payload() -> None:
    event = optional_event(
        'di.optional.resolve',
        package='pkg',
        spec='1',
        status='missing',
        version=None,
        error=_Error('boom'),
        context={},
    )
    assert event.severity == SEVERITY_ERROR
    assert event.payload['error_code'] == 'E-1'


def test_optional_event_payload_without_error() -> None:
    event = optional_event(
        'di.optional.resolve',
        package='pkg',
        spec=None,
        status=None,
        version=None,
        error=None,
        context={},
    )
    assert event.severity == SEVERITY_INFO
    assert 'error' not in event.payload


def test_optional_event_payload_error_without_code() -> None:
    class _NoCodeError(Exception):
        pass

    event = optional_event(
        'di.optional.resolve',
        package='pkg',
        spec=None,
        status=None,
        version=None,
        error=_NoCodeError('boom'),
        context={},
    )
    assert event.severity == SEVERITY_ERROR
    assert 'error_code' not in event.payload
