"""Tests for di_effect_core.runtime.invocation.web.scopes."""

# ============================================================================
# Imports
# ============================================================================

import pytest
from pyrsistent import pmap

from di_effect_core.keys.core import NameKey
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.runtime.invocation.web.scopes import RequestContext
from di_effect_core.runtime.invocation.web.scopes import get_request_context
from di_effect_core.runtime.invocation.web.scopes import request_context_from_asgi_scope
from di_effect_core.runtime.invocation.web.scopes import request_context_from_headers
from di_effect_core.runtime.invocation.web.scopes import request_context_from_wsgi_environ
from di_effect_core.runtime.invocation.web.scopes import request_scope
from di_effect_core.runtime.invocation.web.scopes import wrap_asgi_app
from di_effect_core.runtime.invocation.web.scopes import wrap_wsgi_app

# ============================================================================
# Tests
# ============================================================================


def test_request_context_normalization():
    context = RequestContext(
        request_id=' req ',
        user_id=' user ',
        trace_id=' trace ',
        metadata={'role': 'admin'},
    )

    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'
    assert context.metadata == pmap({'role': 'admin'})


def test_request_context_optional_fields_absent():
    context = RequestContext()
    assert context.request_id is None
    assert context.user_id is None
    assert context.trace_id is None


def test_request_scope_binds_context_and_metadata():
    context = RequestContext(request_id='req')
    marker = object()

    with request_scope(context, bindings={'extra': marker}):
        assert get_request_context() is context
        assert ScopeManager.get_request_instance(NameKey('extra')) is marker

    assert get_request_context() is None


def test_request_scope_without_context():
    with request_scope():
        assert get_request_context() is None


def test_request_context_from_headers():
    context = request_context_from_headers(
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
    assert context.metadata == pmap({'source': 'headers'})


def test_request_context_from_headers_empty_or_missing():
    context = request_context_from_headers({'x-request-id': '  '})
    assert context.request_id is None
    assert context.user_id is None
    assert context.trace_id is None


def test_request_context_from_headers_none():
    context = request_context_from_headers(None)
    assert context.request_id is None
    assert context.user_id is None
    assert context.trace_id is None


def test_request_context_from_headers_bytes():
    context = request_context_from_headers({b'x-request-id': b'req'})
    assert context.request_id == 'req'


def test_request_context_from_headers_invalid_value():
    with pytest.raises(TypeError):
        request_context_from_headers({'x-request-id': 123})


def test_request_context_from_asgi_scope():
    scope = {
        'headers': [
            (b'x-request-id', b'req'),
            (b'x-user-id', b'user'),
            (b'x-trace-id', b'trace'),
        ],
    }
    context = request_context_from_asgi_scope(scope)
    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'


def test_request_context_from_asgi_scope_str_headers():
    scope = {
        'headers': [
            ('x-request-id', 'req'),
        ],
    }
    context = request_context_from_asgi_scope(scope)
    assert context.request_id == 'req'


def test_request_context_from_asgi_scope_no_headers():
    context = request_context_from_asgi_scope({})
    assert context.request_id is None


def test_request_context_from_wsgi_environ():
    environ = {
        'HTTP_X_REQUEST_ID': 'req',
        'HTTP_X_USER_ID': 'user',
        'HTTP_X_TRACE_ID': 'trace',
    }
    context = request_context_from_wsgi_environ(environ)
    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'


def test_wrap_wsgi_app():
    def app(environ, start_response):
        current = get_request_context()
        assert current is not None
        start_response('200 OK', [])
        return current.request_id

    wrapped = wrap_wsgi_app(
        app,
        context_factory=lambda env: RequestContext(request_id=env['REQUEST_ID']),
    )

    result = wrapped({'REQUEST_ID': 'demo'}, lambda status, headers: None)
    assert result == 'demo'


def test_wrap_wsgi_app_without_context_factory():
    def app(environ, start_response):
        assert get_request_context() is None
        start_response('200 OK', [])
        return 'ok'

    wrapped = wrap_wsgi_app(app)
    result = wrapped({}, lambda status, headers: None)
    assert result == 'ok'


@pytest.mark.asyncio
async def test_wrap_asgi_app():
    async def app(scope, receive, send):
        current = get_request_context()
        assert current is not None
        return current.request_id

    async def receive():
        return None

    async def send(message):
        return None

    wrapped = wrap_asgi_app(
        app,
        context_factory=lambda scope: RequestContext(request_id=scope['request_id']),
    )

    result = await wrapped({'request_id': 'demo'}, receive, send)
    assert result == 'demo'


@pytest.mark.asyncio
async def test_wrap_asgi_app_without_context_factory():
    async def app(scope, receive, send):
        assert get_request_context() is None
        return 'ok'

    async def receive():
        return None

    async def send(message):
        return None

    wrapped = wrap_asgi_app(app)
    result = await wrapped({}, receive, send)
    assert result == 'ok'
