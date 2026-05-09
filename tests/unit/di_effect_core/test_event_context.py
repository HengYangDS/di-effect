"""Tests for event context helpers."""

# ============================================================================
# Imports
# ============================================================================

from types import MappingProxyType

import di_effect_core.events.context as context_module

# ============================================================================
# Tests
# ============================================================================


def test_event_context_binds_and_resets() -> None:
    assert context_module.current_event_context() == {}
    with context_module.event_context(correlation_id='  abc  ', scope_id=123):
        current = context_module.current_event_context()
        assert current['correlation_id'] == 'abc'
        assert current['scope_id'] == '123'
    assert context_module.current_event_context() == {}


def test_event_context_map_merges_and_preserves_existing() -> None:
    with context_module.event_context(run_id='run'):
        merged = context_module.event_context_map(None)
        assert merged['run_id'] == 'run'

        payload = {'run_id': 'override', 'extra': 1}
        merged_dict = context_module.event_context_map(payload)
        assert merged_dict['run_id'] == 'override'
        assert merged_dict['extra'] == 1

        proxy = MappingProxyType({'other': 'x'})
        merged_proxy = context_module.event_context_map(proxy)
        assert merged_proxy['run_id'] == 'run'
        assert merged_proxy['other'] == 'x'


def test_event_context_trace_and_span_ids() -> None:
    with context_module.event_context(trace_id=' trace ', span_id='span'):
        current = context_module.current_event_context()
        assert current['trace_id'] == 'trace'
        assert current['span_id'] == 'span'
    assert context_module._coerce_context_id(None) is None
    assert context_module._coerce_context_id('   ') is None


def test_new_scope_id_format() -> None:
    scope_id = context_module.new_scope_id()
    assert isinstance(scope_id, str)
    assert len(scope_id) == 32
