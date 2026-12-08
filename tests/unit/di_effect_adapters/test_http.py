"""Tests for di_effect_adapters.network.http."""

# ============================================================================
# Imports
# ============================================================================

from email.message import Message
from typing import Literal
from typing import Self
from urllib.error import HTTPError
from urllib.request import Request

import pytest

from di_effect_adapters.network.http import HttpStatusError
from di_effect_adapters.network.http import http_network_errors
from di_effect_adapters.network.http import send_http_request

# ============================================================================
# Fakes
# ============================================================================


class _UrllibResponse:
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def read(self) -> bytes:
        return self._payload

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> Literal[False]:
        return False


class _HttpxResponse:
    def __init__(self, status_code: int, content: object = None) -> None:
        self.status_code = status_code
        if content is not None:
            self.content = content


# ============================================================================
# Tests
# ============================================================================


def test_urllib_request_carries_method_headers_body_and_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[Request, object]] = []

    def urlopen(request: Request, timeout: object = None) -> _UrllibResponse:
        calls.append((request, timeout))
        return _UrllibResponse(b"payload")

    monkeypatch.setattr("di_effect_adapters.network.http.urlopen", urlopen)
    body = send_http_request(
        "POST",
        "https://api.example.com/orders",
        headers={"X-Trace": 1},
        body=b"{}",
        timeout=2.5,
    )

    assert body == b"payload"
    ((request, timeout),) = calls
    assert request.get_method() == "POST"
    assert request.data == b"{}"
    assert {key.lower(): value for key, value in request.headers.items()} == {"x-trace": "1"}
    assert timeout == 2.5


def test_urllib_status_raises_status_error_caused_by_the_original(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    error = HTTPError("https://api.example.com", 503, "unavailable", Message(), None)

    def urlopen(request: Request, timeout: object = None) -> _UrllibResponse:
        raise error

    monkeypatch.setattr("di_effect_adapters.network.http.urlopen", urlopen)
    with error:
        with pytest.raises(HttpStatusError) as caught:
            send_http_request("GET", "https://api.example.com")
        # The adapter leaves the cause open, so that a caller that raises it on may read its body.
        assert error.fp is not None
        assert not error.fp.closed
    assert caught.value.status_code == 503
    assert caught.value.__cause__ is error


def test_status_error_close_releases_the_urllib_response() -> None:
    error = HTTPError("https://api.example.com", 503, "unavailable", Message(), None)
    status = HttpStatusError(503)
    status.__cause__ = error

    assert error.fp is not None
    assert not error.fp.closed
    status.close()
    assert error.fp.closed
    HttpStatusError(503).close()


def test_httpx_request_returns_content_as_bytes() -> None:
    calls = []

    class _Httpx:
        @staticmethod
        def request(method: str, url: str, **kwargs: object) -> object:
            calls.append((method, url, kwargs))
            return _HttpxResponse(200, '{"ok": true}')

    body = send_http_request(
        "GET",
        "https://api.example.com",
        headers={"X-Trace": "1"},
        timeout=1.0,
        transport="httpx",
        httpx_module=_Httpx,
    )

    assert body == b'{"ok": true}'
    assert calls == [
        (
            "GET",
            "https://api.example.com",
            {"headers": {"X-Trace": "1"}, "content": None, "timeout": 1.0},
        )
    ]


def test_httpx_response_without_content_is_read() -> None:
    class _Readable(_HttpxResponse):
        def read(self) -> bytes:
            return b"read"

    class _Httpx:
        @staticmethod
        def request(*_args: object, **_kwargs: object) -> object:
            return _Readable(200)

    assert (
        send_http_request("GET", "https://x.test", transport="httpx", httpx_module=_Httpx)
        == b"read"
    )


def test_httpx_status_raises_status_error() -> None:
    class _Httpx:
        @staticmethod
        def request(*_args: object, **_kwargs: object) -> object:
            return _HttpxResponse(429, b"")

    with pytest.raises(HttpStatusError) as caught:
        send_http_request("GET", "https://x.test", transport="httpx", httpx_module=_Httpx)
    assert caught.value.status_code == 429
    assert caught.value.__cause__ is None


def test_httpx_module_without_request_is_refused() -> None:
    with pytest.raises(TypeError, match="httpx request function not found"):
        send_http_request("GET", "https://x.test", transport="httpx", httpx_module=object())


def test_unknown_transport_is_refused() -> None:
    with pytest.raises(ValueError, match="urllib or httpx"):
        send_http_request("GET", "https://x.test", transport="curl")


def test_network_errors_follow_the_transport() -> None:
    import httpx

    assert http_network_errors(transport="urllib") == (OSError,)
    errors = http_network_errors(transport="httpx", httpx_module=httpx)
    assert errors[0] is OSError
    assert {httpx.NetworkError, httpx.TimeoutException, httpx.RemoteProtocolError} <= set(errors)
    assert httpx.ProxyError in errors
