"""Tests for di_effect_surface.context.invocation."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_compat.runtime.map_backend import map_backend
from di_effect_core.events.context import current_event_context
from di_effect_core.keys.core import NameKey
from di_effect_core.scope.manager import ScopeManager
from di_effect_surface.context.invocation import DEFAULT_INVOCATION_KEY
from di_effect_surface.context.invocation import InvocationContext
from di_effect_surface.context.invocation import get_invocation_context
from di_effect_surface.context.invocation import invocation_context_from_mapping
from di_effect_surface.context.invocation import invocation_context_scope

# ============================================================================
# Tests
# ============================================================================


def test_invocation_context_normalization() -> None:
    context = InvocationContext(
        request_id=' req ',
        user_id=' user ',
        trace_id=' trace ',
        metadata={'origin': 'surface'},
    )

    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'
    assert context.metadata == map_backend({'origin': 'surface'})


def test_invocation_context_from_mapping_extracts_ids() -> None:
    context = invocation_context_from_mapping(
        {
            'X-Request-Id': ' req ',
            'x-user-id': ' user ',
            'x-trace-id': ' trace ',
        },
        metadata={'source': 'mapping'},
    )

    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'
    assert context.metadata == map_backend({'source': 'mapping'})


def test_invocation_context_scope_binds_alias_and_event_context() -> None:
    context = InvocationContext(request_id='req-1', trace_id='trace-1')
    marker = object()

    with invocation_context_scope(
        context,
        alias_keys=('web.request',),
        bindings={'extra': marker},
    ):
        assert get_invocation_context() is context
        assert ScopeManager.get_request_instance(NameKey(DEFAULT_INVOCATION_KEY)) is context
        assert ScopeManager.get_request_instance(NameKey('web.request')) is context
        assert ScopeManager.get_request_instance(NameKey('extra')) is marker
        assert current_event_context() == {
            'correlation_id': 'req-1',
            'trace_id': 'trace-1',
        }

    assert get_invocation_context() is None
    assert current_event_context() == {}
