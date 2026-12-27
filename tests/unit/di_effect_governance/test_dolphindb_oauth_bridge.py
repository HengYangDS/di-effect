"""Tests for the DolphinDB OAuth 2.0 bridge."""

# ============================================================================
# Imports
# ============================================================================

import io
import json
import threading
import urllib.parse
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler
from http.server import ThreadingHTTPServer
from typing import Any

import pytest

from di_effect_governance.identity.dolphindb_oauth_bridge import DEFAULT_DOLPHINDB_SCOPE
from di_effect_governance.identity.dolphindb_oauth_bridge import DolphinDBOAuthBridge

SCOPE = "openid profile urn:zitadel:iam:user:resourceowner"


class _Stub:
    """Capture upstream requests and answer them with a configured status and body."""

    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []
        self.status = 200
        self.body = b'{"access_token":"token","token_type":"Bearer"}'
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", 0))
                self._record(self.rfile.read(length).decode("utf-8"))

            def do_GET(self) -> None:
                self._record("")

            def _record(self, body: str) -> None:
                stub.requests.append(
                    {
                        "method": self.command,
                        "path": self.path,
                        "authorization": self.headers.get("Authorization"),
                        "content_type": self.headers.get("Content-Type"),
                        "body": body,
                    }
                )
                self.send_response(stub.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(stub.body)))
                self.end_headers()
                self.wfile.write(stub.body)

            def log_message(self, *_: object) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def base(self) -> str:
        return f"http://127.0.0.1:{self.server.server_address[1]}"

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def stub() -> Iterator[_Stub]:
    server = _Stub()
    yield server
    server.close()


def _call(
    bridge: DolphinDBOAuthBridge,
    method: str,
    path: str,
    *,
    body: str = "",
    authorization: str | None = None,
) -> tuple[str, dict[str, str], bytes]:
    captured: dict[str, Any] = {}
    environ: dict[str, Any] = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body.encode("utf-8")),
    }
    if authorization:
        environ["HTTP_AUTHORIZATION"] = authorization

    def start_response(status: str, headers: list[tuple[str, str]], *_: object) -> object:
        captured["status"], captured["headers"] = status, dict(headers)
        return lambda data: data

    result = b"".join(bridge(environ, start_response))
    return captured["status"], captured["headers"], result


def _bridge(stub: _Stub, *, scope: str | None = None) -> DolphinDBOAuthBridge:
    return DolphinDBOAuthBridge(
        token_url=stub.base + "/oauth/v2/token",
        userinfo_url=stub.base + "/oidc/v1/userinfo",
        **({} if scope is None else {"scope": scope}),
    )


def test_token_request_gains_the_scope_and_passes_the_response_through(stub: _Stub) -> None:
    status, headers, body = _call(
        _bridge(stub),
        "POST",
        "/token",
        body="client_id=probe-svc&client_secret=secret&grant_type=client_credentials",
    )
    assert status == "200 OK"
    assert headers["Content-Type"] == "application/json"
    assert body == stub.body
    request = stub.requests[-1]
    assert (request["method"], request["path"]) == ("POST", "/oauth/v2/token")
    assert request["content_type"] == "application/x-www-form-urlencoded"
    assert urllib.parse.parse_qs(request["body"]) == {
        "client_id": ["probe-svc"],
        "client_secret": ["secret"],
        "grant_type": ["client_credentials"],
        "scope": [DEFAULT_DOLPHINDB_SCOPE],
    }


def test_a_token_request_with_a_scope_keeps_it_and_a_custom_scope_is_used(stub: _Stub) -> None:
    _call(
        _bridge(stub, scope="openid profile"),
        "POST",
        "/token",
        body="grant_type=client_credentials&scope=openid+offline_access",
    )
    assert urllib.parse.parse_qs(stub.requests[-1]["body"])["scope"] == ["openid offline_access"]
    _call(
        _bridge(stub, scope="openid profile"),
        "POST",
        "/token",
        body="grant_type=client_credentials",
    )
    assert urllib.parse.parse_qs(stub.requests[-1]["body"])["scope"] == ["openid profile"]


def test_userinfo_is_forwarded_with_the_bearer_token(stub: _Stub) -> None:
    stub.body = json.dumps({"sub": "u1", "preferred_username": "team-a-svc"}).encode()
    status, headers, body = _call(
        _bridge(stub), "GET", "/userinfo", authorization="Bearer access-token"
    )
    assert status == "200 OK"
    assert headers["Content-Type"] == "application/json"
    assert json.loads(body)["preferred_username"] == "team-a-svc"
    request = stub.requests[-1]
    assert (request["method"], request["path"]) == ("GET", "/oidc/v1/userinfo")
    assert request["authorization"] == "Bearer access-token"


def test_wrong_path_or_method_is_refused_without_an_upstream_call(stub: _Stub) -> None:
    bridge = _bridge(stub)
    assert _call(bridge, "GET", "/token")[0] == "405 Method Not Allowed"
    assert _call(bridge, "POST", "/userinfo")[0] == "405 Method Not Allowed"
    assert _call(bridge, "GET", "/other")[0] == "404 Not Found"
    assert stub.requests == []


def test_an_upstream_error_status_is_passed_through(stub: _Stub) -> None:
    stub.status = 400
    stub.body = b'{"error":"invalid_request"}'
    status, _, body = _call(_bridge(stub), "POST", "/token", body="grant_type=client_credentials")
    assert status == "400 Bad Request"
    assert body == stub.body


def test_unreachable_upstream_returns_bad_gateway() -> None:
    bridge = DolphinDBOAuthBridge(
        token_url="http://127.0.0.1:1/token",
        userinfo_url="http://127.0.0.1:1/userinfo",
        timeout=1.0,
    )
    status, _, body = _call(bridge, "POST", "/token", body="grant_type=client_credentials")
    assert status == "502 Bad Gateway"
    assert json.loads(body) == {"error": "upstream_unavailable"}
