"""Tests for ``di_effect_surface.transport.web``."""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterator
from typing import Mapping
from typing import Optional

import pytest

import di_effect_surface.transport.web as web_module
import di_effect_surface.transport.web_context as web_context_module
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_core.keys.core import NameKey
from di_effect_core.scope.manager import ScopeManager
from di_effect_stdlib.interop.headers import header_mapping_from

# ============================================================================
# Fakes
# ============================================================================


@frozen
class DummyRequest:
    scope: Optional[Mapping[str, object]] = None
    headers: Optional[object] = None
    environ: Optional[Mapping[str, object]] = None


# ============================================================================
# Private Helpers
# ============================================================================


class BadHeaders:
    def __iter__(self) -> Iterator[int]:
        return iter([1])


# ============================================================================
# Tests
# ============================================================================


def test_request_context_normalization() -> None:
    context = web_module.RequestContext(
        request_id=' req ',
        user_id=' user ',
        trace_id=' trace ',
        metadata={'role': 'admin'},
    )

    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'
    assert context.metadata == map_backend({'role': 'admin'})


def test_request_context_optional_fields_absent() -> None:
    context = web_module.RequestContext()
    assert context.request_id is None
    assert context.user_id is None
    assert context.trace_id is None


def test_request_scope_binds_context_and_metadata() -> None:
    context = web_module.RequestContext(request_id='req')
    marker = object()

    with web_module.request_scope(context, bindings={'extra': marker}):
        assert web_module.get_request_context() is context
        assert ScopeManager.get_request_instance(NameKey('extra')) is marker

    assert web_module.get_request_context() is None


def test_request_scope_without_context() -> None:
    with web_module.request_scope():
        assert web_module.get_request_context() is None


def test_request_context_from_headers() -> None:
    context = web_context_module.request_context_from_headers(
        {
            'X-Request-Id': ' req ',
            'x-user-id': ' user ',
            'X-Trace-Id': ' trace ',
        },
        metadata={'source': 'headers'},
    )

    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'
    assert context.metadata == map_backend({'source': 'headers'})


def test_request_context_from_headers_empty_or_missing() -> None:
    context = web_context_module.request_context_from_headers({'x-request-id': '  '})
    assert context.request_id is None
    assert context.user_id is None
    assert context.trace_id is None


def test_request_context_from_headers_none() -> None:
    context = web_context_module.request_context_from_headers(None)
    assert context.request_id is None
    assert context.user_id is None
    assert context.trace_id is None


def test_request_context_from_headers_bytes() -> None:
    context = web_context_module.request_context_from_headers({b'x-request-id': b'req'})
    assert context.request_id == 'req'


def test_request_context_from_headers_invalid_value() -> None:
    with pytest.raises(TypeError):
        web_context_module.request_context_from_headers({'x-request-id': 123})


def test_request_context_from_asgi_scope() -> None:
    scope = {
        'headers': [
            (b'x-request-id', b'req'),
            (b'x-user-id', b'user'),
            (b'x-trace-id', b'trace'),
        ],
    }
    context = web_context_module.request_context_from_asgi_scope(scope)
    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'


def test_request_context_from_asgi_scope_str_headers() -> None:
    scope = {'headers': [('x-request-id', 'req')]}
    context = web_context_module.request_context_from_asgi_scope(scope)
    assert context.request_id == 'req'


def test_request_context_from_asgi_scope_no_headers() -> None:
    context = web_context_module.request_context_from_asgi_scope({})
    assert context.request_id is None


def test_request_context_from_wsgi_environ() -> None:
    environ = {
        'HTTP_X_REQUEST_ID': 'req',
        'HTTP_X_USER_ID': 'user',
        'HTTP_X_TRACE_ID': 'trace',
    }
    context = web_context_module.request_context_from_wsgi_environ(environ)
    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'


def test_headers_to_mapping_variants() -> None:
    assert header_mapping_from(None) is None
    assert header_mapping_from({'x': 'y'}) == {'x': 'y'}
    assert header_mapping_from([('x', 'y')]) == {'x': 'y'}
    assert header_mapping_from(BadHeaders()) is None


def test_request_context_from_starlette_request_scope() -> None:
    scope = {
        'headers': [
            (b'x-request-id', b'req'),
            (b'x-user-id', b'user'),
            (b'x-trace-id', b'trace'),
        ],
    }
    request = DummyRequest(scope=scope)
    context = web_context_module.request_context_from_starlette_request(request)
    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'


def test_request_context_from_starlette_request_headers() -> None:
    headers = [
        ('x-request-id', 'req'),
        ('x-user-id', 'user'),
        ('x-trace-id', 'trace'),
    ]
    request = DummyRequest(headers=headers)
    context = web_context_module.request_context_from_starlette_request(request)
    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'


def test_request_context_from_starlette_request_empty() -> None:
    request = DummyRequest()
    context = web_context_module.request_context_from_starlette_request(request)
    assert context.request_id is None
    assert context.user_id is None
    assert context.trace_id is None


def test_request_context_from_flask_request_environ() -> None:
    environ = {
        'HTTP_X_REQUEST_ID': 'req',
        'HTTP_X_USER_ID': 'user',
        'HTTP_X_TRACE_ID': 'trace',
    }
    request = DummyRequest(environ=environ)
    context = web_context_module.request_context_from_flask_request(request)
    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'


def test_request_context_from_flask_request_headers_fallback() -> None:
    request = DummyRequest(headers={'x-request-id': 'req'})
    context = web_context_module.request_context_from_flask_request(request)
    assert context.request_id == 'req'


def test_wrap_wsgi_app() -> None:
    def app(environ: Mapping[str, object], start_response: object) -> Optional[str]:
        current = web_module.get_request_context()
        assert current is not None
        start_response('200 OK', [])
        return current.request_id

    wrapped = web_module.wrap_wsgi_app(
        app,
        context_factory=lambda env: web_module.RequestContext(request_id=env['REQUEST_ID']),
    )

    result = wrapped({'REQUEST_ID': 'demo'}, lambda status, headers: None)
    assert result == 'demo'


def test_wrap_wsgi_app_without_context_factory() -> None:
    def app(environ: Mapping[str, object], start_response: object) -> str:
        assert web_module.get_request_context() is None
        start_response('200 OK', [])
        return 'ok'

    wrapped = web_module.wrap_wsgi_app(app)
    result = wrapped({}, lambda status, headers: None)
    assert result == 'ok'


@pytest.mark.asyncio
async def test_wrap_asgi_app() -> None:
    async def app(scope: Mapping[str, object], receive: object, send: object) -> Optional[str]:
        current = web_module.get_request_context()
        assert current is not None
        return current.request_id

    async def receive() -> None:
        return None

    async def send(message: object) -> None:
        return None

    wrapped = web_module.wrap_asgi_app(
        app,
        context_factory=lambda scope: web_module.RequestContext(request_id=scope['request_id']),
    )

    result = await wrapped({'request_id': 'demo'}, receive, send)
    assert result == 'demo'


@pytest.mark.asyncio
async def test_wrap_asgi_app_without_context_factory() -> None:
    async def app(scope: Mapping[str, object], receive: object, send: object) -> str:
        assert web_module.get_request_context() is None
        return 'ok'

    async def receive() -> None:
        return None

    async def send(message: object) -> None:
        return None

    wrapped = web_module.wrap_asgi_app(app)
    result = await wrapped({}, receive, send)
    assert result == 'ok'
