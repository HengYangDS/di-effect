"""Tests for ``di_effect_core.scope.asyncio``."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_core.scope.asyncio as scope_asyncio_module
from di_effect_core.keys.core import NameKey
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.asyncio
async def test_request_scope_sets_context() -> None:
    assert ScopeManager.current() is None
    async with scope_asyncio_module.request_scope(user='demo') as scope_context:
        assert ScopeManager.current() is scope_context
        assert scope_context.get(NameKey('user')) == 'demo'
    assert ScopeManager.current() is None


@pytest.mark.asyncio
async def test_session_scope_sets_context() -> None:
    assert ScopeManager.current_session() is None
    async with scope_asyncio_module.session_scope(tenant='acme') as scope_context:
        assert ScopeManager.current_session() is scope_context
        assert scope_context.get(NameKey('tenant')) == 'acme'
    assert ScopeManager.current_session() is None
