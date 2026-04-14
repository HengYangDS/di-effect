"""Tests for di_effect_core.runtime.invocation.web.adapters."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_core.runtime.invocation.web.adapters as web_adapters
from di_effect_stdlib.headers import header_mapping_from

# ============================================================================
# Helpers
# ============================================================================


class DummyRequest:
    def __init__(self, scope=None, headers=None, environ=None):
        self.scope = scope
        self.headers = headers
        self.environ = environ


class BadHeaders:
    def __iter__(self):
        return iter([1])


# ============================================================================
# Tests
# ============================================================================


def test_headers_to_mapping_variants():
    assert header_mapping_from(None) is None
    assert header_mapping_from({'x': 'y'}) == {'x': 'y'}
    assert header_mapping_from([('x', 'y')]) == {'x': 'y'}
    assert header_mapping_from(BadHeaders()) is None


def test_request_context_from_starlette_request_scope():
    scope = {
        'headers': [
            (b'x-request-id', b'req'),
            (b'x-user-id', b'user'),
            (b'x-trace-id', b'trace'),
        ],
    }
    request = DummyRequest(scope=scope)
    context = web_adapters.request_context_from_starlette_request(request)
    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'


def test_request_context_from_starlette_request_headers():
    headers = [
        ('x-request-id', 'req'),
        ('x-user-id', 'user'),
        ('x-trace-id', 'trace'),
    ]
    request = DummyRequest(headers=headers)
    context = web_adapters.request_context_from_starlette_request(request)
    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'


def test_request_context_from_starlette_request_empty():
    request = DummyRequest()
    context = web_adapters.request_context_from_starlette_request(request)
    assert context.request_id is None
    assert context.user_id is None
    assert context.trace_id is None


def test_request_context_from_flask_request_environ():
    environ = {
        'HTTP_X_REQUEST_ID': 'req',
        'HTTP_X_USER_ID': 'user',
        'HTTP_X_TRACE_ID': 'trace',
    }
    request = DummyRequest(environ=environ)
    context = web_adapters.request_context_from_flask_request(request)
    assert context.request_id == 'req'
    assert context.user_id == 'user'
    assert context.trace_id == 'trace'


def test_request_context_from_flask_request_headers_fallback():
    request = DummyRequest(headers={'x-request-id': 'req'})
    context = web_adapters.request_context_from_flask_request(request)
    assert context.request_id == 'req'
