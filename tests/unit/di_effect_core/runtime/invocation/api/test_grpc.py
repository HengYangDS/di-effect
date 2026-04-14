"""Tests for di_effect_core.runtime.invocation.api.grpc."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_core.runtime.invocation.api.grpc as grpc_module
from di_effect_core.runtime.invocation.api.grpc import DEFAULT_GRPC_CONTEXT_KEY
from di_effect_core.runtime.invocation.api.grpc import create_grpc_channel
from di_effect_core.runtime.invocation.api.grpc import grpc_context_from_call
from di_effect_core.runtime.invocation.api.grpc import grpc_context_scope
from di_effect_core.keys.core import NameKey
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Tests
# ============================================================================


def test_grpc_context_from_call_methods():
    class FakeCall:
        def method(self):
            return ' /service '

        def peer(self):
            return ' peer '

        def invocation_metadata(self):
            return [('a', '1')]

    context = grpc_context_from_call(FakeCall())
    assert context.method == '/service'
    assert context.peer == 'peer'
    assert context.metadata == {'a': '1'}


def test_grpc_context_from_call_invalid_metadata():
    class FakeCall:
        def invocation_metadata(self):
            return 'bad'

    with pytest.raises(TypeError):
        grpc_context_from_call(FakeCall())


def test_grpc_context_from_call_missing_metadata():
    class FakeCall:
        pass

    context = grpc_context_from_call(FakeCall())
    assert context.metadata == {}


def test_grpc_context_from_call_non_iterable_metadata():
    class FakeCall:
        def invocation_metadata(self):
            return object()

    with pytest.raises(TypeError):
        grpc_context_from_call(FakeCall())


def test_grpc_context_scope_binds_context():
    class FakeCall:
        def invocation_metadata(self):
            return []

    with grpc_context_scope(FakeCall()) as context:
        stored = ScopeManager.get_request_instance(NameKey(DEFAULT_GRPC_CONTEXT_KEY))
        assert stored is context

    assert ScopeManager.get_request_instance(NameKey(DEFAULT_GRPC_CONTEXT_KEY)) is None


def test_create_grpc_channel_insecure_and_secure():
    calls = []

    class FakeGrpc:
        @staticmethod
        def insecure_channel(target, **kwargs):
            calls.append(('insecure', target, kwargs))
            return 'insecure'

        @staticmethod
        def secure_channel(target, credentials, **kwargs):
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


def test_create_grpc_channel_missing_factory():
    class FakeGrpc:
        insecure_channel = None

    with pytest.raises(AttributeError):
        create_grpc_channel('localhost', grpc_module=FakeGrpc)


def test_create_grpc_channel_secure_requires_credentials():
    class FakeGrpc:
        @staticmethod
        def secure_channel(*_args, **_kwargs):
            return 'secure'

    with pytest.raises(ValueError):
        create_grpc_channel('localhost', secure=True, grpc_module=FakeGrpc)


def test_create_grpc_channel_missing_secure_channel():
    class FakeGrpc:
        secure_channel = None

    with pytest.raises(AttributeError):
        create_grpc_channel('localhost', secure=True, credentials='creds', grpc_module=FakeGrpc)


def test_create_grpc_channel_missing_dependency(monkeypatch):
    class FakeOptional:
        def require(self, _feature=''):
            raise RuntimeError('missing')

    monkeypatch.setattr(grpc_module, '_GRPC', FakeOptional())
    with pytest.raises(RuntimeError):
        create_grpc_channel('localhost')
