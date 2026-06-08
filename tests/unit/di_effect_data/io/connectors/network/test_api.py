"""Tests for API source connectors."""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Literal
from typing import Self
from urllib.error import HTTPError

import pytest

from di_effect_data.io.connectors.network.api.source import read_api_source
from di_effect_data.io.connectors.registration.network.api import register_api_io
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Tests
# ============================================================================


def test_read_api_source_rejects_non_mapping_params() -> None:
    with pytest.raises(TypeError):
        read_api_source({'source.url': 'https://api.example.com', 'source.params': 1})


def test_read_api_source_json_retry_and_query(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakeResponse:
        def __init__(self, payload: bytes) -> None:
            self._payload = payload

        def read(self) -> bytes:
            return self._payload

        def __enter__(self) -> Self:
            return self

        def __exit__(self, exc_type: object, exc: object, tb: object) -> Literal[False]:
            return False

    class _ApiStub:
        def __init__(self) -> None:
            self.calls: list[tuple[object, object]] = []
            self.attempt = 0

        def __call__(self, request: object, timeout: object = None) -> object:
            self.calls.append((request, timeout))
            self.attempt += 1
            if self.attempt == 1:
                raise HTTPError(request.full_url, 500, 'boom', {}, None)
            return _FakeResponse(b'{"ok": true}')

    stub = _ApiStub()
    monkeypatch.setattr('di_effect_data.io.connectors.network.api.source.urlopen', stub)

    metadata = {
        'source.url': 'https://api.example.com/orders',
        'source.format': 'json',
        'source.retry.attempts': 2,
        'source.retry.on_status': [500],
        'source.params': {
            'method': 'POST',
            'query': {'limit': 5},
            'json': {'payload': 'ok'},
            'headers': {'X-Trace': '1'},
        },
    }
    payload = read_api_source(metadata)
    assert payload == {'ok': True}
    assert len(stub.calls) == 2
    request, timeout = stub.calls[-1]
    assert request.get_method() == 'POST'
    assert 'limit=5' in request.full_url
    headers = {key.lower(): value for key, value in request.headers.items()}
    assert headers['content-type'] == 'application/json'
    assert timeout is None
    assert request.data == json.dumps({'payload': 'ok'}).encode('utf-8')


def test_read_api_source_form_body_and_text(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakeResponse:
        def __init__(self, payload: bytes) -> None:
            self._payload = payload

        def read(self) -> bytes:
            return self._payload

        def __enter__(self) -> Self:
            return self

        def __exit__(self, exc_type: object, exc: object, tb: object) -> Literal[False]:
            return False

    class _ApiStub:
        def __init__(self) -> None:
            self.calls: list[tuple[object, object]] = []

        def __call__(self, request: object, timeout: object = None) -> object:
            self.calls.append((request, timeout))
            return _FakeResponse(b'hello')

    stub = _ApiStub()
    monkeypatch.setattr('di_effect_data.io.connectors.network.api.source.urlopen', stub)

    metadata = {
        'source.url': 'https://api.example.com/data',
        'source.format': 'text',
        'source.params': {
            'method': 'PUT',
            'query': 'a=1',
            'body': {'x': 'y'},
        },
    }
    payload = read_api_source(metadata)
    assert payload == 'hello'
    request, _ = stub.calls[-1]
    assert request.get_method() == 'PUT'
    assert 'a=1' in request.full_url
    headers = {key.lower(): value for key, value in request.headers.items()}
    assert headers['content-type'] == 'application/x-www-form-urlencoded'
    assert request.data == b'x=y'


def test_read_api_source_httpx_transport_retry() -> None:
    class _Response:
        def __init__(self, status_code: int, content: bytes) -> None:
            self.status_code = status_code
            self.content = content

    class _Httpx:
        calls = []

        @staticmethod
        def request(method: str, url: str, **kwargs: object) -> object:
            _Httpx.calls.append((method, url, kwargs))
            if len(_Httpx.calls) == 1:
                return _Response(503, b'')
            return _Response(200, b'{"ok": true}')

    payload = read_api_source(
        {
            'source.url': 'https://api.example.com/data',
            'source.format': 'json',
            'source.retry.attempts': 2,
            'source.params': {'transport': 'httpx', 'headers': {'X-Trace': '1'}},
        },
        httpx_module=_Httpx,
    )

    assert payload == {'ok': True}
    assert len(_Httpx.calls) == 2
    assert _Httpx.calls[-1][0] == 'GET'
    assert _Httpx.calls[-1][2]['headers'] == {'X-Trace': '1'}


def test_register_api_io_passes_injected_httpx_transport() -> None:
    class _Response:
        status_code = 200
        content = '{"ok": true}'

    class _Httpx:
        calls = []

        @staticmethod
        def request(method: str, url: str, **kwargs: object) -> object:
            _Httpx.calls.append((method, url, kwargs))
            return _Response()

    manager = IOManager()
    register_api_io(manager, httpx_module=_Httpx)

    payload = manager.read(
        {
            'source.type': 'api',
            'source.url': 'https://api.example.com/data',
            'source.format': 'json',
            'source.params': {'transport': 'httpx'},
        }
    )

    assert payload == {'ok': True}
    assert _Httpx.calls[-1][1] == 'https://api.example.com/data'


def test_read_api_source_rejects_unknown_transport() -> None:
    with pytest.raises(ValueError, match='transport'):
        read_api_source(
            {
                'source.url': 'https://api.example.com',
                'source.params': {'transport': 'custom'},
            }
        )


def test_read_api_source_rejects_non_http_scheme() -> None:
    with pytest.raises(ValueError, match='http or https'):
        read_api_source({'source.url': 'file:///tmp/orders.json', 'source.format': 'json'})


def test_read_api_source_rejects_headers_type() -> None:
    with pytest.raises(TypeError):
        read_api_source(
            {
                'source.url': 'https://api.example.com',
                'source.params': {'headers': ['bad']},
            }
        )
