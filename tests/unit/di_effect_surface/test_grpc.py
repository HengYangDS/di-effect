"""Tests for ``di_effect_surface.transport.grpc``."""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Tuple

import pytest

import di_effect_surface.transport.grpc as grpc_module
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.keys.core import NameKey
from di_effect_core.scope.manager import ScopeManager
from di_effect_surface.transport.grpc import DEFAULT_GRPC_CONTEXT_KEY
from di_effect_surface.transport.grpc import create_grpc_channel
from di_effect_surface.transport.grpc import grpc_context_from_call
from di_effect_surface.transport.grpc import grpc_context_scope

# ============================================================================
# Tests
# ============================================================================


def test_grpc_context_from_call_methods() -> None:
    class FakeCall:
        def method(self) -> str:
            return ' /service '

        def peer(self) -> str:
            return ' peer '

        def invocation_metadata(self) -> List[Tuple[str, str]]:
            return [('a', '1')]

    context = grpc_context_from_call(FakeCall())
    assert context.method == '/service'
    assert context.peer == 'peer'
    assert context.metadata == {'a': '1'}


def test_grpc_context_from_call_invalid_metadata() -> None:
    class FakeCall:
        def invocation_metadata(self) -> str:
            return 'bad'

    with pytest.raises(TypeError):
        grpc_context_from_call(FakeCall())


def test_grpc_context_from_call_missing_metadata() -> None:
    class FakeCall:
        pass

    context = grpc_context_from_call(FakeCall())
    assert context.metadata == {}


def test_grpc_context_from_call_non_iterable_metadata() -> None:
    class FakeCall:
        def invocation_metadata(self) -> object:
            return object()

    with pytest.raises(TypeError):
        grpc_context_from_call(FakeCall())


def test_grpc_context_scope_binds_context() -> None:
    class FakeCall:
        def invocation_metadata(self) -> List[Tuple[str, str]]:
            return []

    with grpc_context_scope(FakeCall()) as context:
        stored = ScopeManager.get_request_instance(NameKey(DEFAULT_GRPC_CONTEXT_KEY))
        assert stored is context

    assert ScopeManager.get_request_instance(NameKey(DEFAULT_GRPC_CONTEXT_KEY)) is None


def test_create_grpc_channel_insecure_and_secure() -> None:
    calls = []

    class FakeGrpc:
        @staticmethod
        def insecure_channel(target: str, **kwargs: object) -> str:
            calls.append(('insecure', target, kwargs))
            return 'insecure'

        @staticmethod
        def secure_channel(target: str, credentials: object, **kwargs: object) -> str:
            calls.append(('secure', target, credentials, kwargs))
            return 'secure'

    assert create_grpc_channel('localhost', grpc_module=FakeGrpc) == 'insecure'
    assert (
        create_grpc_channel('localhost', secure=True, credentials='creds', grpc_module=FakeGrpc)
        == 'secure'
    )
    assert calls == [
        ('insecure', 'localhost', {}),
        ('secure', 'localhost', 'creds', {}),
    ]


def test_create_grpc_channel_missing_factory() -> None:
    class FakeGrpc:
        insecure_channel = None

    with pytest.raises(AttributeError):
        create_grpc_channel('localhost', grpc_module=FakeGrpc)


def test_create_grpc_channel_secure_requires_credentials() -> None:
    class FakeGrpc:
        @staticmethod
        def secure_channel(*_args: object, **_kwargs: object) -> str:
            return 'secure'

    with pytest.raises(ValueError):
        create_grpc_channel('localhost', secure=True, grpc_module=FakeGrpc)


def test_create_grpc_channel_missing_secure_channel() -> None:
    class FakeGrpc:
        secure_channel = None

    with pytest.raises(AttributeError):
        create_grpc_channel('localhost', secure=True, credentials='creds', grpc_module=FakeGrpc)


def test_create_grpc_channel_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeOptional:
        def require(self, _feature: str = '') -> object:
            raise RuntimeError('missing')

    monkeypatch.setattr(grpc_module, '_GRPC', FakeOptional())
    with pytest.raises(DependencyError):
        create_grpc_channel('localhost')
