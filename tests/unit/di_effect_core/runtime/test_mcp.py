"""Tests for ``di_effect_surface.transport.mcp``."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_surface.transport.mcp as mcp_module
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_surface.transport.mcp import mcp_client_session
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_mcp_client_session_uses_module() -> None:
    class FakeSession:
        def __init__(self, read: object, write: object) -> None:
            self.read = read
            self.write = write

    fake_module = TestNamespace(ClientSession=FakeSession)
    session = mcp_client_session('read', 'write', mcp_module=fake_module)
    assert isinstance(session, FakeSession)
    assert session.read == 'read'
    assert session.write == 'write'


def test_mcp_client_session_missing_class() -> None:
    fake_module = TestNamespace()
    with pytest.raises(AttributeError):
        mcp_client_session('read', 'write', mcp_module=fake_module)


def test_mcp_client_session_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeOptional:
        def require(self, _feature: str = '') -> object:
            raise RuntimeError('missing')

    monkeypatch.setattr(mcp_module, '_MCP', FakeOptional())
    with pytest.raises(DependencyError):
        mcp_client_session('read', 'write')


def test_mcp_client_session_dependency_error(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeOptional:
        def require(self, _feature: str = '') -> object:
            raise DependencyError('missing')

    monkeypatch.setattr(mcp_module, '_MCP', FakeOptional())
    with pytest.raises(DependencyError):
        mcp_client_session('read', 'write')
