"""Regression tests for the 2026-12-30 repository audit findings in di-effect-governance."""

# ============================================================================
# Imports
# ============================================================================

import io
import threading
from http.server import BaseHTTPRequestHandler
from http.server import ThreadingHTTPServer
from typing import Any
from typing import cast

import pytest

from di_effect_governance.identity.dolphindb_oauth_bridge import DolphinDBOAuthBridge
from di_effect_governance.identity.principals import agent_principal
from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.declaration import PolicyRule
from di_effect_governance.policy.gateway import AccessDeniedError
from di_effect_governance.policy.gateway import AgentReadGateway
from di_effect_governance.policy.gateway_http import _wsgi
from di_effect_governance.policy.gateway_http import edge as edge_module
from di_effect_governance.policy.gateway_http.edge import GatewayEdge
from di_effect_governance.policy.native_owners import kubernetes_namespaces


def _policy(*rules: PolicyRule) -> PolicyList:
    return PolicyList(version="2026-12-30.1", rules=rules)


# ============================================================================
# Tests
# ============================================================================


def test_a_condition_key_the_gateway_cannot_evaluate_refuses_the_read() -> None:
    policy = _policy(
        PolicyRule(
            rule_id="staging-only",
            subject="agent:research",
            team="quant",
            actions=("read",),
            resource="curated.bars",
            conditions={"environment": "staging"},
        )
    )
    gateway = AgentReadGateway(policy)
    agent = agent_principal("agent:research", "person:alice", team="quant")
    with pytest.raises(AccessDeniedError):
        gateway.read(agent, table="curated.bars", purpose="research")


def test_colliding_team_slugs_are_refused() -> None:
    policy = _policy(
        PolicyRule(rule_id="a", subject="*", team="Quant-One", actions=("read",), resource="x"),
        PolicyRule(rule_id="b", subject="*", team="quant_one", actions=("read",), resource="y"),
    )
    with pytest.raises(ValueError, match="slug"):
        kubernetes_namespaces(policy)


class _RedirectingHandler(BaseHTTPRequestHandler):
    def _redirect(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)
        self.send_response(302)
        self.send_header("Location", "http://127.0.0.1:1/target")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self) -> None:  # noqa: N802
        self._redirect()

    def do_GET(self) -> None:  # noqa: N802
        self._redirect()

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


def test_the_oauth_bridge_does_not_follow_a_redirect() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _RedirectingHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_address[1]}"
        bridge = DolphinDBOAuthBridge(
            token_url=f"{base}/oauth/v2/token", userinfo_url=f"{base}/oidc/v1/userinfo"
        )
        status, _headers, _body = _call(
            bridge, "POST", "/token", body="grant_type=x", authorization="Basic abc"
        )
    finally:
        server.shutdown()
        server.server_close()
    assert status.split(" ", 1)[0] == "302"


def _call(
    bridge: DolphinDBOAuthBridge,
    method: str,
    path: str,
    *,
    body: str = "",
    authorization: str | None = None,
    length: str | None = None,
) -> tuple[str, dict[str, str], bytes]:
    captured: dict[str, Any] = {}
    environ: dict[str, Any] = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "CONTENT_LENGTH": str(len(body)) if length is None else length,
        "wsgi.input": io.BytesIO(body.encode("utf-8")),
    }
    if authorization:
        environ["HTTP_AUTHORIZATION"] = authorization

    def start_response(status: str, headers: list[tuple[str, str]], *_: object) -> object:
        captured["status"], captured["headers"] = status, dict(headers)
        return lambda data: data

    result = b"".join(bridge(environ, start_response))
    return captured["status"], captured["headers"], result


def test_the_oauth_bridge_refuses_a_bad_or_oversized_content_length() -> None:
    bridge = DolphinDBOAuthBridge(
        token_url="http://127.0.0.1:1/oauth/v2/token",
        userinfo_url="http://127.0.0.1:1/oidc/v1/userinfo",
    )
    status, _, _ = _call(bridge, "POST", "/token", body="x", length="abc")
    assert status.startswith("400")
    status, _, _ = _call(bridge, "POST", "/token", body="x", length="-5")
    assert status.startswith("400")
    status, _, _ = _call(bridge, "POST", "/token", body="x", length=str(2_000_000))
    assert status.startswith("413")


def test_the_wsgi_helpers_are_shared() -> None:
    assert edge_module._respond is _wsgi.respond_json


def test_edge_refresh_does_not_block_requests_with_a_cached_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    edge = GatewayEdge(
        issuer="https://issuer.example", audience="aud", gateway=cast("AgentReadGateway", object())
    )
    sentinel = object()
    object.__setattr__(edge, "_verifier", sentinel)
    object.__setattr__(edge, "_fetched_at", edge.clock() - 4000)
    started, gate = threading.Event(), threading.Event()

    def slow_load(_now: float) -> None:
        started.set()
        gate.wait(5)

    monkeypatch.setattr(GatewayEdge, "_load_keys", lambda _self, now: slow_load(now))
    first = threading.Thread(target=edge._current_verifier)
    first.start()
    try:
        assert started.wait(5)
        result: dict[str, object] = {}

        def hit() -> None:
            result["verifier"] = edge._current_verifier()

        second = threading.Thread(target=hit, daemon=True)
        second.start()
        second.join(1.0)
        assert result.get("verifier") is sentinel
    finally:
        gate.set()
        first.join(5)
        monkeypatch.undo()
