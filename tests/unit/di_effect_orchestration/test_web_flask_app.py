"""Tests for the shared web_flask WSGI app."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Tuple

from di_effect_orchestration.runtime.web_flask_app import app
from tests._json import parse_json_document_text

# ============================================================================
# Private Helpers
# ============================================================================


def _run_wsgi(
    environ: Dict[str, object],
) -> Tuple[str, Dict[str, str], Dict[str, object]]:
    captured: Dict[str, object] = {}

    def start_response(status: str, headers: List[Tuple[str, str]]) -> None:
        captured['status'] = status
        captured['headers'] = dict(headers)

    body = b''.join(app(environ, start_response))
    return (
        str(captured['status']),
        dict(captured['headers']),
        parse_json_document_text(body.decode('utf-8')),
    )


# ============================================================================
# Tests
# ============================================================================


def test_health_endpoint_returns_ok_payload() -> None:
    status, headers, payload = _run_wsgi(
        {
            'PATH_INFO': '/health',
            'REQUEST_METHOD': 'GET',
        }
    )

    assert status == '200 OK'
    assert headers['Content-Type'] == 'application/json'
    assert payload == {'status': 'ok'}


def test_root_endpoint_returns_request_metadata_payload() -> None:
    status, headers, payload = _run_wsgi(
        {
            'PATH_INFO': '/',
            'REQUEST_METHOD': 'GET',
            'HTTP_X_REQUEST_ID': 'req-123',
            'HTTP_X_USER_ID': 'user-1',
            'HTTP_X_TRACE_ID': 'trace-9',
        }
    )

    assert status == '200 OK'
    assert headers['Content-Type'] == 'application/json'
    assert payload == {
        'request_id': 'req-123',
        'user_id': 'user-1',
        'trace_id': 'trace-9',
        'universe': 'a_share',
        'service': 'factor_api',
        'metadata': {},
    }


def test_missing_path_returns_not_found_error() -> None:
    status, _headers, payload = _run_wsgi(
        {
            'PATH_INFO': '/missing',
            'REQUEST_METHOD': 'GET',
        }
    )

    assert status == '404 Not Found'
    assert payload == {'error': 'not_found'}


def test_non_get_method_returns_method_not_allowed_error() -> None:
    status, _headers, payload = _run_wsgi(
        {
            'PATH_INFO': '/health',
            'REQUEST_METHOD': 'POST',
        }
    )

    assert status == '405 Method Not Allowed'
    assert payload == {'error': 'method_not_allowed'}
