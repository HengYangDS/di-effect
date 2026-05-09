"""Tests for event envelope helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
from di_effect_core.events.constants import SEVERITY_ERROR
from di_effect_core.events.context import event_context
from di_effect_core.events.context import event_context_map
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.events.envelope import build_event
from di_effect_core.events.payloads import computation_event
from di_effect_core.events.payloads import dependency_event

# ============================================================================
# Tests
# ============================================================================


def test_event_envelope_to_dict() -> None:
    event = EventEnvelope(
        name='demo',
        timestamp=1.25,
        severity=SEVERITY_ERROR,
        payload={'a': 1},
        context={'b': 2},
        tags=('t1', 't2'),
    )
    payload = event.to_dict()
    assert payload['name'] == 'demo'
    assert payload['timestamp'] == 1.25
    assert payload['schema_version'] == EVENT_SCHEMA_VERSION
    assert payload['severity'] == SEVERITY_ERROR
    assert payload['payload'] == {'a': 1}
    assert payload['context'] == {'b': 2}
    assert payload['tags'] == ['t1', 't2']


def test_computation_event_label_fallback() -> None:
    class NoName:
        pass

    event = computation_event('di.computation.start', NoName(), {})
    assert event.payload['computation'] == 'NoName'


def test_dependency_event_includes_error_code() -> None:
    class CustomError(Exception):
        code = 'DI-TEST-001'

    event = dependency_event(
        'di.resolve.error',
        int,
        'request',
        {},
        error=CustomError('boom'),
    )
    assert event.payload['error_code'] == 'DI-TEST-001'


def test_event_context_binds_values() -> None:
    with event_context(correlation_id='corr-1', run_id='run-2'):
        event = computation_event('di.computation.start', object(), {})
    assert event.context['correlation_id'] == 'corr-1'
    assert event.context['run_id'] == 'run-2'


def test_event_context_map_reuses_dict() -> None:
    context = {'custom': 'value'}
    with event_context(correlation_id='corr-1'):
        mapped = event_context_map(context)
        event = build_event('di.custom', context=context)
    assert mapped is context
    assert event.context is context
    assert context['correlation_id'] == 'corr-1'
    assert event.context['custom'] == 'value'
