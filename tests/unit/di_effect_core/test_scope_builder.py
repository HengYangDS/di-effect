"""Tests for scope context builder."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.keys.core import NameKey
from di_effect_core.scope.builder import ContextBuilder
from di_effect_core.scope.builder import context_builder
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Tests
# ============================================================================


def test_context_builder_normalizes_key_and_bindings() -> None:
    builder = ContextBuilder(key='  ctx  ', bindings={'alpha': 1})
    assert builder.key == 'ctx'

    with builder.scope({'value': 2}):
        assert builder.get() == {'value': 2}
        assert ScopeManager.get_request_instance(NameKey('alpha')) == 1


def test_context_builder_wraps_handler() -> None:
    builder = context_builder('ctx')

    def handler() -> object:
        return builder.get()

    wrapped = builder.wrap(handler, context_factory=lambda: 'payload')
    assert wrapped() == 'payload'


def test_context_builder_scope_binds_context() -> None:
    builder = context_builder('ctx')
    payload = {'value': 3}
    with builder.scope(payload):
        assert builder.get() == payload
        assert ScopeManager.get_request_instance(NameKey('ctx')) == payload


def test_context_builder_scope_without_context() -> None:
    builder = context_builder('ctx')
    with builder.scope():
        assert builder.get() is None


@pytest.mark.asyncio
async def test_context_builder_wraps_async_handler() -> None:
    builder = context_builder('ctx')

    async def handler() -> object:
        return builder.get()

    wrapped = builder.wrap_async(handler, context_factory=lambda: 'async')
    assert await wrapped() == 'async'
