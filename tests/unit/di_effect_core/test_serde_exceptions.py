"""Tests for exception serialization helpers."""

# ============================================================================
# Imports
# ============================================================================

import datetime

import pytest

import di_effect_core.serde.exceptions as exceptions

# ============================================================================
# Tests
# ============================================================================


def test_serialize_exception_structured_and_traceback() -> None:
    class StructuredSample(Exception):
        def __init__(self, message: str) -> None:
            super().__init__(message)
            self.message = message
            self.code = 'E-STRUCT'
            self.context = {'token': 'secret', 'value': 3}
            self.timestamp = datetime.datetime(2026, 2, 25, tzinfo=datetime.timezone.utc)
            self.metadata = {'meta': True}
            self.fingerprint = 'structured-sample'

    inner = ValueError('inner')
    try:
        raise StructuredSample('boom')
    except StructuredSample as exc:
        exc.__cause__ = inner
        payload = exceptions.serialize_exception(
            exc,
            include_traceback=True,
            exclude_keys={'token'},
        )

    assert payload['type'] == 'StructuredSample'
    assert payload['context'] == {'value': 3}
    assert payload['code'] == 'E-STRUCT'
    assert payload['fingerprint'] == 'structured-sample'
    assert 'traceback' in payload
    assert payload['cause']['type'] == 'ValueError'


def test_serialize_exception_context_mapping_no_traceback() -> None:
    class ContextError(Exception):
        def __init__(self, message: str) -> None:
            super().__init__(message)
            self.context = {'a': 1}
            self.message = message
            self.code = 'E-CONTEXT'

    err = ContextError('oops')
    payload = exceptions.serialize_exception(err, include_traceback=True)
    assert payload['type'] == 'ContextError'
    assert payload['context'] == {'a': 1}
    assert payload['code'] == 'E-CONTEXT'
    assert 'traceback' not in payload
    assert isinstance(payload.get('timestamp'), str)


def test_serialize_exception_cycle_and_depth_guard() -> None:
    err = RuntimeError('boom')
    cycle = exceptions.serialize_exception(err, seen={id(err)})
    assert cycle['type'] == 'CycleDetected'

    outer = RuntimeError('outer')
    outer.__cause__ = ValueError('inner')
    payload = exceptions.serialize_exception(outer, max_depth=0)
    assert 'cause' not in payload


@pytest.mark.parametrize('recursive', [True, False])
def test_serialize_exception_recursive_toggle(recursive: bool) -> None:
    outer = RuntimeError('outer')
    outer.__cause__ = ValueError('inner')
    payload = exceptions.serialize_exception(outer, recursive=recursive)
    if recursive:
        assert payload.get('cause', {}).get('type') == 'ValueError'
    else:
        assert 'cause' not in payload
