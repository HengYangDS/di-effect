"""Tests for API source connectors."""

# ============================================================================
# Imports
# ============================================================================

import json
from email.message import Message
from types import SimpleNamespace
from typing import Literal
from typing import Self
from urllib.error import HTTPError
from urllib.request import Request

import pytest

from di_effect_data.io.connectors.network.api.plan import resolve_http_request_plan
from di_effect_data.io.connectors.network.api.source import read_api_source
from di_effect_data.io.connectors.registration.network.api import register_api_io
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Tests
# ============================================================================


def test_read_api_source_rejects_non_mapping_params() -> None:
    with pytest.raises(TypeError):
        read_api_source({"source.url": "https://api.example.com", "source.params": 1})


@pytest.mark.parametrize(
    ("url", "query", "expected"),
    [
        (
            "https://api.example.com/orders?cursor=old",
            {"page": 2},
            "https://api.example.com/orders?cursor=old&page=2",
        ),
        (
            "https://api.example.com/orders#section",
            "page=2",
            "https://api.example.com/orders?page=2#section",
        ),
        (
            "https://api.example.com/orders?cursor=old#section",
            {"tag": ["a b", "c&d"]},
            "https://api.example.com/orders?cursor=old&tag=a+b&tag=c%26d#section",
        ),
    ],
)
def test_request_query_preserves_url_components(url: str, query: object, expected: str) -> None:
    params = {"query": query}
    plan = resolve_http_request_plan({"source.url": url, "source.params": params})

    assert plan.url == expected
    assert params == {"query": query}


@pytest.mark.parametrize("header_name", ["content-type", "CONTENT-TYPE", "Content-Type"])
@pytest.mark.parametrize("body_key", ["json", "body"])
def test_request_body_preserves_explicit_content_type(header_name: str, body_key: str) -> None:
    headers = {header_name: "application/vnd.example+json"}
    params = {"headers": headers, body_key: {"item": "value"}}
    plan = resolve_http_request_plan(
        {"source.url": "https://api.example.com/orders", "source.params": params}
    )

    assert plan.headers == headers
    assert headers == {header_name: "application/vnd.example+json"}
    assert params == {"headers": headers, body_key: {"item": "value"}}


def test_registered_api_sends_composed_query_and_explicit_media_type() -> None:
    import httpx

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params.multi_items() == [
            ("cursor", "old"),
            ("tag", "a b"),
            ("tag", "c&d"),
        ]
        assert request.headers.get_list("content-type") == ["application/vnd.example+json"]
        assert json.loads(request.content) == {"item": "value"}
        return httpx.Response(200, json={"ok": True})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        manager = IOManager()
        register_api_io(manager, httpx_module=SimpleNamespace(request=client.request))
        payload = manager.read(
            {
                "source.type": "api",
                "source.url": "https://api.example.com/orders?cursor=old#section",
                "source.format": "json",
                "source.params": {
                    "transport": "httpx",
                    "method": "POST",
                    "query": {"tag": ["a b", "c&d"]},
                    "headers": {"content-type": "application/vnd.example+json"},
                    "json": {"item": "value"},
                },
            }
        )
    assert payload == {"ok": True}


@pytest.mark.parametrize(
    ("field", "explicit", "fallback", "attribute", "expected"),
    [
        ("attempts", 0, 3, "attempts", 1),
        ("wait_s", 0.0, 5.0, "wait_s", 0.0),
        ("backoff", 0.0, 3.0, "backoff", 0.0),
        ("max_wait_s", 0.0, 5.0, "max_wait_s", 0.0),
        ("jitter_s", 0.0, 1.0, "jitter_s", 0.0),
        ("on_status", [], [503], "status_set", frozenset()),
        ("on_status", "", "503", "status_set", frozenset()),
    ],
)
def test_explicit_retry_values_override_parameter_defaults(
    field: str, explicit: object, fallback: object, attribute: str, expected: object
) -> None:
    metadata = {
        "source.url": "https://api.example.com/data",
        f"source.retry.{field}": explicit,
        "source.params": {f"retry.{field}": fallback},
    }
    plan = resolve_http_request_plan(metadata)

    assert getattr(plan, attribute) == expected
    assert metadata["source.params"] == {f"retry.{field}": fallback}


@pytest.mark.parametrize("query", [{}, ""])
def test_explicit_empty_query_does_not_send_the_fallback(query: object) -> None:
    plan = resolve_http_request_plan(
        {
            "source.url": "https://api.example.com/data?cursor=old#section",
            "source.params": {"query": query, "params": {"unexpected": "fallback"}},
        }
    )

    assert plan.url == "https://api.example.com/data?cursor=old#section"


@pytest.mark.parametrize("body", [b"", "", {}])
def test_registered_api_preserves_an_explicit_empty_body(body: object) -> None:
    import httpx

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.content == b""
        if isinstance(body, dict):
            assert request.headers["content-type"] == "application/x-www-form-urlencoded"
        return httpx.Response(200, json={"ok": True})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        manager = IOManager()
        register_api_io(manager, httpx_module=SimpleNamespace(request=client.request))
        payload = manager.read(
            {
                "source.type": "api",
                "source.url": "https://api.example.com/data",
                "source.format": "json",
                "source.params": {
                    "transport": "httpx",
                    "method": "POST",
                    "body": body,
                    "data": {"unexpected": "fallback"},
                },
            }
        )
    assert payload == {"ok": True}


def test_explicit_empty_retry_policy_does_not_repeat_a_registered_request() -> None:
    import httpx

    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(503)

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(RuntimeError, match="status 503"),
    ):
        manager = IOManager()
        register_api_io(manager, httpx_module=SimpleNamespace(request=client.request))
        manager.read(
            {
                "source.type": "api",
                "source.url": "https://api.example.com/data",
                "source.retry.attempts": 3,
                "source.retry.on_status": [],
                "source.params": {"transport": "httpx", "retry.on_status": [503]},
            }
        )
    assert len(requests) == 1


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
            self.calls: list[tuple[Request, object]] = []
            self.errors: list[HTTPError] = []
            self.attempt = 0

        def __call__(self, request: Request, timeout: object = None) -> object:
            self.calls.append((request, timeout))
            self.attempt += 1
            if self.attempt == 1:
                self.errors.append(HTTPError(request.full_url, 500, "boom", Message(), None))
                raise self.errors[-1]
            return _FakeResponse(b'{"ok": true}')

    stub = _ApiStub()
    monkeypatch.setattr("di_effect_adapters.network.http.urlopen", stub)

    metadata = {
        "source.url": "https://api.example.com/orders",
        "source.format": "json",
        "source.retry.attempts": 2,
        "source.retry.on_status": [500],
        "source.params": {
            "method": "POST",
            "query": {"limit": 5},
            "json": {"payload": "ok"},
            "headers": {"X-Trace": "1"},
        },
    }
    payload = read_api_source(metadata)
    assert payload == {"ok": True}
    assert len(stub.calls) == 2
    # The retried status is discarded, so its response is released.
    assert [error.fp.closed for error in stub.errors if error.fp is not None] == [True]
    request, timeout = stub.calls[-1]
    assert request.get_method() == "POST"
    assert "limit=5" in request.full_url
    headers = {key.lower(): value for key, value in request.headers.items()}
    assert headers["content-type"] == "application/json"
    assert timeout is None
    assert request.data == json.dumps({"payload": "ok"}).encode("utf-8")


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
            self.calls: list[tuple[Request, object]] = []

        def __call__(self, request: Request, timeout: object = None) -> object:
            self.calls.append((request, timeout))
            return _FakeResponse(b"hello")

    stub = _ApiStub()
    monkeypatch.setattr("di_effect_adapters.network.http.urlopen", stub)

    metadata = {
        "source.url": "https://api.example.com/data",
        "source.format": "text",
        "source.params": {
            "method": "PUT",
            "query": "a=1",
            "body": {"x": "y"},
        },
    }
    payload = read_api_source(metadata)
    assert payload == "hello"
    request, _ = stub.calls[-1]
    assert request.get_method() == "PUT"
    assert "a=1" in request.full_url
    headers = {key.lower(): value for key, value in request.headers.items()}
    assert headers["content-type"] == "application/x-www-form-urlencoded"
    assert request.data == b"x=y"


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
                return _Response(503, b"")
            return _Response(200, b'{"ok": true}')

    payload = read_api_source(
        {
            "source.url": "https://api.example.com/data",
            "source.format": "json",
            "source.retry.attempts": 2,
            "source.params": {"transport": "httpx", "headers": {"X-Trace": "1"}},
        },
        httpx_module=_Httpx,
    )

    assert payload == {"ok": True}
    assert len(_Httpx.calls) == 2
    assert _Httpx.calls[-1][0] == "GET"
    assert _Httpx.calls[-1][2]["headers"] == {"X-Trace": "1"}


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
            "source.type": "api",
            "source.url": "https://api.example.com/data",
            "source.format": "json",
            "source.params": {"transport": "httpx"},
        }
    )

    assert payload == {"ok": True}
    assert _Httpx.calls[-1][1] == "https://api.example.com/data"


def test_read_api_source_rejects_unknown_transport() -> None:
    with pytest.raises(ValueError, match="transport"):
        read_api_source(
            {
                "source.url": "https://api.example.com",
                "source.params": {"transport": "custom"},
            }
        )


def test_read_api_source_rejects_non_http_scheme() -> None:
    with pytest.raises(ValueError, match="http or https"):
        read_api_source({"source.url": "file:///tmp/orders.json", "source.format": "json"})


def test_read_api_source_rejects_headers_type() -> None:
    with pytest.raises(TypeError):
        read_api_source(
            {
                "source.url": "https://api.example.com",
                "source.params": {"headers": ["bad"]},
            }
        )


@pytest.mark.parametrize("status_code", [401, 403, 418])
def test_httpx_status_outside_retry_policy_is_not_resent(status_code: int) -> None:
    import httpx

    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(status_code, json={"error": "terminal"})

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(RuntimeError, match=f"status {status_code}"),
    ):
        read_api_source(
            {
                "source.url": "https://api.example.com/data",
                "source.retry.attempts": 3,
                "source.params": {"transport": "httpx"},
            },
            httpx_module=SimpleNamespace(request=client.request),
        )
    assert len(requests) == 1


@pytest.mark.parametrize(
    "error",
    [
        TypeError("invalid request"),
        ValueError("invalid configuration"),
        RuntimeError("invalid SDK"),
    ],
)
def test_httpx_request_contract_errors_are_not_retried(error: Exception) -> None:
    calls = []

    def request(*args: object, **kwargs: object) -> object:
        calls.append((args, kwargs))
        raise error

    with pytest.raises(type(error), match=str(error)) as caught:
        read_api_source(
            {
                "source.url": "https://api.example.com/data",
                "source.retry.attempts": 3,
                "source.params": {"transport": "httpx"},
            },
            httpx_module=SimpleNamespace(request=request),
        )
    assert caught.value is error
    assert len(calls) == 1


@pytest.mark.parametrize("error_name", ["LocalProtocolError", "UnsupportedProtocol", "InvalidURL"])
def test_httpx_configuration_failure_is_not_retried(
    error_name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    import httpx

    requests = []
    error = getattr(httpx, error_name)("invalid request")

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        raise error

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(type(error), match="invalid request") as caught,
    ):
        monkeypatch.setattr(httpx, "request", client.request)
        read_api_source(
            {
                "source.url": "https://api.example.com/data",
                "source.retry.attempts": 3,
                "source.params": {"transport": "httpx"},
            },
            httpx_module=httpx,
        )
    assert caught.value is error
    assert len(requests) == 1


@pytest.mark.parametrize(
    "error_name", ["ConnectError", "ReadTimeout", "RemoteProtocolError", "ProxyError"]
)
def test_httpx_network_failure_retries_through_the_declared_sdk(
    error_name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    import httpx

    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if len(requests) == 1:
            raise getattr(httpx, error_name)("temporary failure", request=request)
        return httpx.Response(200, json={"ok": True})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        monkeypatch.setattr(httpx, "request", client.request)
        payload = read_api_source(
            {
                "source.url": "https://api.example.com/data",
                "source.format": "json",
                "source.retry.attempts": 2,
                "source.params": {"transport": "httpx"},
            },
            httpx_module=httpx,
        )
    assert payload == {"ok": True}
    assert len(requests) == 2


@pytest.mark.parametrize("failure_kind", ["status", "network"])
def test_httpx_retry_exhaustion_preserves_terminal_failure(
    failure_kind: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    import httpx

    requests = []
    network_error = httpx.ConnectError("unavailable")

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if failure_kind == "network":
            raise network_error
        return httpx.Response(503)

    expected_error = httpx.ConnectError if failure_kind == "network" else RuntimeError
    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(expected_error) as caught,
    ):
        monkeypatch.setattr(httpx, "request", client.request)
        read_api_source(
            {
                "source.url": "https://api.example.com/data",
                "source.retry.attempts": 2,
                "source.params": {"transport": "httpx"},
            },
            httpx_module=httpx,
        )
    assert len(requests) == 2
    if failure_kind == "network":
        assert caught.value is network_error
    else:
        assert "status 503" in str(caught.value)


@pytest.mark.parametrize("status_code", [401, 503])
def test_urllib_terminal_status_preserves_the_original_error(
    status_code: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = []
    errors: list[HTTPError] = []

    def request(request: Request, timeout: object = None) -> object:
        calls.append(request)
        errors.append(HTTPError(request.full_url, status_code, "terminal", Message(), None))
        raise errors[-1]

    monkeypatch.setattr("di_effect_adapters.network.http.urlopen", request)
    with pytest.raises(HTTPError) as caught:
        read_api_source({"source.url": "https://api.example.com/data", "source.retry.attempts": 2})
    with caught.value:
        assert caught.value is errors[-1]
        assert caught.value.__context__ is None
        assert len(calls) == (2 if status_code == 503 else 1)
        # Every retried error is released; the one the read ends with stays open for its caller.
        assert [error.fp.closed for error in errors if error.fp is not None] == [
            *[True] * (len(errors) - 1),
            False,
        ]


@pytest.mark.parametrize("jitter", [0.0, 0.4])
def test_retry_backoff_is_capped_and_sleeps_only_between_attempts(
    jitter: float, monkeypatch: pytest.MonkeyPatch
) -> None:
    import httpx

    requests = []
    sleeps = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(503 if len(requests) < 4 else 200, json={"ok": True})

    monkeypatch.setattr("di_effect_data.io.connectors.network.api.source.time.sleep", sleeps.append)
    monkeypatch.setattr(
        "di_effect_data.io.connectors.network.api.source.random.random", lambda: 0.5
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        payload = read_api_source(
            {
                "source.url": "https://api.example.com/data",
                "source.format": "json",
                "source.retry.attempts": 4,
                "source.retry.wait_s": 0.5,
                "source.retry.backoff": 2.0,
                "source.retry.max_wait_s": 1.0,
                "source.retry.jitter_s": jitter,
                "source.params": {"transport": "httpx"},
            },
            httpx_module=SimpleNamespace(request=client.request),
        )
    assert payload == {"ok": True}
    assert len(requests) == 4
    assert sleeps == pytest.approx([0.5 + jitter / 2, 1.0 + jitter / 2, 1.0 + jitter / 2])
