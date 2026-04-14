"""Tests for MCP helpers."""

# ============================================================================
# Imports
# ============================================================================

import types

import pytest

import di_effect_core.runtime.invocation.api.mcp as mcp_module
from di_effect_core.runtime.invocation.api.mcp import mcp_client_session
from di_effect_core.exceptions.optional import DependencyError

# ============================================================================
# Tests
# ============================================================================


def test_mcp_client_session_uses_module():
    class FakeSession:
        def __init__(self, read, write):
            self.read = read
            self.write = write

    fake_module = types.SimpleNamespace(ClientSession=FakeSession)
    session = mcp_client_session('read', 'write', mcp_module=fake_module)
    assert isinstance(session, FakeSession)
    assert session.read == 'read'
    assert session.write == 'write'


def test_mcp_client_session_missing_class():
    fake_module = types.SimpleNamespace()
    with pytest.raises(AttributeError):
        mcp_client_session('read', 'write', mcp_module=fake_module)


def test_mcp_client_session_missing_dependency(monkeypatch):
    class FakeOptional:
        def require(self, _feature=''):
            raise RuntimeError('missing')

    monkeypatch.setattr(mcp_module, '_MCP', FakeOptional())
    with pytest.raises(DependencyError):
        mcp_client_session('read', 'write')


def test_mcp_client_session_dependency_error(monkeypatch):
    class FakeOptional:
        def require(self, _feature=''):
            raise DependencyError('missing')

    monkeypatch.setattr(mcp_module, '_MCP', FakeOptional())
    with pytest.raises(DependencyError):
        mcp_client_session('read', 'write')
