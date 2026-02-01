"""Tests for event envelope helpers."""

from di_effect_core.events import SEVERITY_ERROR
from di_effect_core.events import EventEnvelope
from di_effect_core.events import computation_event


def test_event_envelope_to_dict():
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
    assert payload['severity'] == SEVERITY_ERROR
    assert payload['payload'] == {'a': 1}
    assert payload['context'] == {'b': 2}
    assert payload['tags'] == ['t1', 't2']


def test_computation_event_label_fallback():
    class NoName:
        pass

    event = computation_event('di.computation.start', NoName(), {})
    assert event.payload['computation'] == 'NoName'
