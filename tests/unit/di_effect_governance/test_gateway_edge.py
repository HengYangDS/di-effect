"""Tests for the HTTP gateway edge that verifies bearer tokens and serves the read gateway."""

# ============================================================================
# Imports
# ============================================================================

import io
import json
import threading
import time
from collections.abc import Callable
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler
from http.server import ThreadingHTTPServer
from typing import Any
from typing import NoReturn
from typing import cast

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

import di_effect_governance.runtime.integrations.dependencies as governance_deps
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.core import OptionalDependency
from di_effect_core.optional.dependencies import OptionalDependencyProbe
from di_effect_governance.policy.declaration import PolicyList
from di_effect_governance.policy.declaration import PolicyRule
from di_effect_governance.policy.gateway import AgentReadGateway
from di_effect_governance.policy.gateway_http.edge import GatewayEdge
from di_effect_governance.runtime.integrations.registry import INTEGRATION_OIDC

# ============================================================================
# Test Data
# ============================================================================

AUDIENCE = "di-effect-gateway"
KIND = "urn:di-effect:principal_kind"
TEAM = "urn:zitadel:iam:user:resourceowner:id"

# ============================================================================
# Private Helpers
# ============================================================================


def _key(kid: str) -> tuple[rsa.RSAPrivateKey, dict[str, object]]:
    """Return one RSA private key and its public JWKS entry."""
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk: dict[str, object] = dict(RSAAlgorithm.to_jwk(private.public_key(), as_dict=True))
    jwk.update({"kid": kid, "use": "sig", "alg": "RS256"})
    return private, jwk


def _token(private: rsa.RSAPrivateKey, kid: str, issuer: str, **overrides: object) -> str:
    """Sign one access token for the stub issuer."""
    now = int(time.time())
    claims: dict[str, object] = {
        "iss": issuer,
        "aud": [AUDIENCE],
        "sub": "person-alice",
        "iat": now - 60,
        "nbf": now - 60,
        "exp": now + 3600,
        "jti": "token-1",
        KIND: "person",
        TEAM: "quant",
    }
    claims.update(overrides)
    return jwt.encode(claims, private, algorithm="RS256", headers={"kid": kid})


def _policy() -> PolicyList:
    return PolicyList(
        version="2026-12-28.1",
        rules=(
            PolicyRule(
                rule_id="alice-reads-bars",
                subject="person-alice",
                team="quant",
                actions=("discover", "read"),
                resource="curated.bars",
                conditions={"purpose": "research"},
            ),
            PolicyRule(
                rule_id="alice-reads-notes",
                subject="person-alice",
                team="quant",
                actions=("read",),
                resource="research.notes",
            ),
        ),
    )


class _Provider:
    """Stub OpenID provider serving one discovery document and a rotatable key set."""

    def __init__(self, host: str = "127.0.0.1", advertised_host: str | None = None) -> None:
        self.keys: list[dict[str, object]] = []
        self.paths: list[str] = []
        self.status = 200
        self.advertised_host = advertised_host or host
        provider = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                provider.paths.append(self.path)
                base = provider.base
                if provider.status != 200:
                    body = b"{}"
                elif self.path == "/.well-known/openid-configuration":
                    body = json.dumps({"issuer": base, "jwks_uri": base + "/oauth/v2/keys"}).encode(
                        "utf-8"
                    )
                elif self.path == "/oauth/v2/keys":
                    body = json.dumps({"keys": provider.keys}).encode("utf-8")
                else:
                    body = b"{}"
                self.send_response(provider.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                pass

        self.server = ThreadingHTTPServer((host, 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def base(self) -> str:
        return f"http://{self.advertised_host}:{self.server.server_address[1]}"

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def provider() -> Iterator[_Provider]:
    server = _Provider()
    yield server
    server.close()


def _edge(
    provider: _Provider,
    *,
    clock: Callable[[], float] = time.monotonic,
    ttl: float = 3600.0,
    refresh_cooldown: float = 30.0,
) -> GatewayEdge:
    return GatewayEdge(
        issuer=provider.base,
        audience=AUDIENCE,
        gateway=AgentReadGateway(_policy()),
        ttl=ttl,
        refresh_cooldown=refresh_cooldown,
        clock=clock,
    )


def _call(
    edge: GatewayEdge,
    method: str,
    path: str,
    *,
    query: str = "",
    body: str = "",
    content_length: str | None = None,
    authorization: str | None = None,
) -> tuple[str, dict[str, str], dict[str, Any]]:
    captured: dict[str, Any] = {}
    environ: dict[str, Any] = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "QUERY_STRING": query,
        "CONTENT_LENGTH": str(len(body)) if content_length is None else content_length,
        "wsgi.input": io.BytesIO(body.encode("utf-8")),
    }
    if authorization is not None:
        environ["HTTP_AUTHORIZATION"] = authorization

    def start_response(
        status: str,
        headers: list[tuple[str, str]],
        exc_info: tuple[object, object, object] | None = None,
    ) -> Callable[[bytes], object]:
        captured["status"], captured["headers"] = status, dict(headers)

        def write(data: bytes) -> object:
            return data

        return write

    result = b"".join(edge(environ, start_response))
    return captured["status"], captured["headers"], json.loads(result)


# ============================================================================
# Tests
# ============================================================================


def test_a_bearer_token_lists_visible_tables_and_admits_a_read(
    provider: _Provider,
) -> None:
    private, jwk = _key("key-1")
    provider.keys = [jwk]
    edge = _edge(provider)
    bearer = "Bearer " + _token(private, "key-1", provider.base)

    status, _, body = _call(
        edge,
        "GET",
        "/tables",
        query="purpose=research&candidate=curated.bars&candidate=curated.secret"
        "&candidate=research.notes",
        authorization=bearer,
    )
    assert status == "200 OK"
    assert body == {"tables": ["curated.bars", "research.notes"]}

    status, _, body = _call(
        edge,
        "POST",
        "/read",
        body=json.dumps({"table": "curated.bars", "purpose": "research", "read_mode": "pinned"}),
        authorization=bearer,
    )
    assert status == "200 OK"
    assert body == {
        "table": "curated.bars",
        "read_mode": "pinned",
        "purpose": "research",
        "policy_version": "2026-12-28.1",
    }
    assert provider.paths == ["/.well-known/openid-configuration", "/oauth/v2/keys"]


def test_bad_tokens_and_denied_requests_are_refused_by_status(
    provider: _Provider,
) -> None:
    private, jwk = _key("key-1")
    other, _other_jwk = _key("key-9")
    provider.keys = [jwk]
    edge = _edge(provider)
    good = _token(private, "key-1", provider.base)
    bearer = "Bearer " + good

    for authorization in (
        None,
        "Basic " + good,
        "Bearer ",
        "Bearer not-a-jwt",
        "Bearer " + _token(private, "key-1", provider.base, aud=["other"]),
        "Bearer " + _token(private, "key-1", provider.base, exp=int(time.time()) - 3600),
        "Bearer " + _token(other, "key-9", provider.base),
    ):
        status, headers, body = _call(
            edge,
            "GET",
            "/tables",
            query="purpose=research",
            authorization=authorization,
        )
        assert status == "401 Unauthorized", authorization
        assert headers["WWW-Authenticate"] == "Bearer"
        assert body == {"error": "unauthorized"}
    assert _call(edge, "GET", "/tables")[0] == "401 Unauthorized"

    assert _call(edge, "GET", "/tables", authorization=bearer)[0] == "400 Bad Request"
    assert (
        _call(edge, "GET", "/tables", query="purpose=research&purpose=", authorization=bearer)[0]
        == "400 Bad Request"
    )
    status, _, body = _call(
        edge,
        "POST",
        "/read",
        body=json.dumps({"table": "curated.secret", "purpose": "research"}),
        authorization=bearer,
    )
    assert status == "403 Forbidden"
    assert body["error"] == "access_denied"
    status, _, _ = _call(
        edge,
        "POST",
        "/read",
        body=json.dumps(
            {
                "table": "curated.bars",
                "purpose": "research",
                "direct_bucket_uri": "s3://lake/curated/bars",
            }
        ),
        authorization=bearer,
    )
    assert status == "403 Forbidden"
    for invalid in (
        json.dumps({"table": "curated.bars", "purpose": "research", "read_mode": "bogus"}),
        json.dumps({"table": "curated.bars"}),
        "not json",
        "[]",
    ):
        status, _, body = _call(edge, "POST", "/read", body=invalid, authorization=bearer)
        assert status == "400 Bad Request", invalid
        assert body["error"] == "invalid_request"

    status, headers, _ = _call(edge, "GET", "/read", authorization=bearer)
    assert (status, headers["Allow"]) == ("405 Method Not Allowed", "POST")
    status, headers, _ = _call(edge, "POST", "/tables", authorization=bearer)
    assert (status, headers["Allow"]) == ("405 Method Not Allowed", "GET")
    assert _call(edge, "GET", "/other", authorization=bearer)[0] == "404 Not Found"
    assert (
        _call(edge, "POST", "/read", content_length="-1", authorization=bearer)[0]
        == "400 Bad Request"
    )
    assert (
        _call(edge, "POST", "/read", content_length="2000000", authorization=bearer)[0]
        == "413 Content Too Large"
    )


def test_a_rotated_signing_key_is_fetched_after_the_cooldown(
    provider: _Provider,
) -> None:
    now = [1000.0]
    first, first_jwk = _key("key-1")
    second, second_jwk = _key("key-2")
    provider.keys = [first_jwk]
    edge = _edge(provider, clock=lambda: now[0], refresh_cooldown=60.0)
    query = "purpose=research&candidate=curated.bars"

    assert (
        _call(
            edge,
            "GET",
            "/tables",
            query=query,
            authorization="Bearer " + _token(first, "key-1", provider.base),
        )[0]
        == "200 OK"
    )
    provider.keys = [first_jwk, second_jwk]
    rotated = "Bearer " + _token(second, "key-2", provider.base)
    assert (
        _call(edge, "GET", "/tables", query=query, authorization=rotated)[0] == "401 Unauthorized"
    )
    assert provider.paths.count("/oauth/v2/keys") == 1

    now[0] += 61.0
    assert _call(edge, "GET", "/tables", query=query, authorization=rotated)[0] == "200 OK"
    assert provider.paths.count("/oauth/v2/keys") == 2
    assert provider.paths.count("/.well-known/openid-configuration") == 2
    assert _call(edge, "GET", "/tables", query=query, authorization=rotated)[0] == "200 OK"
    assert provider.paths.count("/oauth/v2/keys") == 2


def test_an_unreachable_provider_is_reported_and_cached_keys_stay_usable(
    provider: _Provider,
) -> None:
    now = [1000.0]
    private, jwk = _key("key-1")
    provider.keys = [jwk]
    edge = _edge(provider, clock=lambda: now[0], ttl=10.0, refresh_cooldown=0.0)
    bearer = "Bearer " + _token(private, "key-1", provider.base)
    query = "purpose=research&candidate=curated.bars"
    assert _call(edge, "GET", "/tables", query=query, authorization=bearer)[0] == "200 OK"

    provider.close()
    now[0] += 11.0
    assert _call(edge, "GET", "/tables", query=query, authorization=bearer)[0] == "200 OK"

    fresh = _edge(provider, clock=lambda: now[0])
    status, _, body = _call(fresh, "GET", "/tables", query=query, authorization=bearer)
    assert status == "503 Service Unavailable"
    assert body == {"error": "identity_provider_unavailable"}


def test_invalid_edge_configuration_is_refused(provider: _Provider) -> None:
    gateway = AgentReadGateway(_policy())
    for overrides in (
        {"issuer": ""},
        {"issuer": "ftp://provider"},
        {"audience": ""},
        {"ttl": -1.0},
        {"refresh_cooldown": -1.0},
    ):
        options: dict[str, Any] = {
            "issuer": provider.base,
            "audience": AUDIENCE,
            "gateway": gateway,
            **overrides,
        }
        with pytest.raises(ValueError):
            GatewayEdge(**options)


def test_a_duplicate_signing_key_id_is_refused_without_a_reload(provider: _Provider) -> None:
    private, jwk = _key("key-1")
    provider.keys = [jwk, dict(jwk)]
    edge = _edge(provider)
    status, _, _ = _call(
        edge,
        "GET",
        "/tables",
        query="purpose=research&candidate=curated.bars",
        authorization="Bearer " + _token(private, "key-1", provider.base),
    )
    assert status == "401 Unauthorized"
    assert provider.paths.count("/oauth/v2/keys") == 1


def test_a_failed_key_load_waits_for_the_cooldown(provider: _Provider) -> None:
    now = [1000.0]
    private, jwk = _key("key-1")
    provider.keys = [jwk]
    provider.status = 500
    edge = _edge(provider, clock=lambda: now[0], refresh_cooldown=30.0)
    bearer = "Bearer " + _token(private, "key-1", provider.base)
    query = "purpose=research&candidate=curated.bars"
    assert (
        _call(edge, "GET", "/tables", query=query, authorization=bearer)[0]
        == "503 Service Unavailable"
    )
    assert len(provider.paths) == 1
    assert (
        _call(edge, "GET", "/tables", query=query, authorization=bearer)[0]
        == "503 Service Unavailable"
    )
    assert len(provider.paths) == 1
    provider.status = 200
    now[0] += 31.0
    assert _call(edge, "GET", "/tables", query=query, authorization=bearer)[0] == "200 OK"
    assert provider.paths.count("/oauth/v2/keys") == 1


def test_an_issuer_with_a_trailing_slash_is_normalized(provider: _Provider) -> None:
    private, jwk = _key("key-1")
    provider.keys = [jwk]
    edge = GatewayEdge(
        issuer=provider.base + "/", audience=AUDIENCE, gateway=AgentReadGateway(_policy())
    )
    status, _, _ = _call(
        edge,
        "GET",
        "/tables",
        query="purpose=research&candidate=curated.bars",
        authorization="Bearer " + _token(private, "key-1", provider.base),
    )
    assert status == "200 OK"


def test_a_missing_oidc_extra_is_reported_unavailable(
    provider: _Provider, monkeypatch: pytest.MonkeyPatch
) -> None:
    class _Missing:
        @property
        def available(self) -> bool:
            return False

        @property
        def version(self) -> str | None:
            return None

        def require(self, _feature: str = "") -> NoReturn:
            raise DependencyError("missing")

        def __enter__(self) -> NoReturn:
            raise DependencyError("missing")

        def __exit__(self, *_: object) -> None:
            return None

    dependencies = dict(governance_deps._GOVERNANCE_DEPENDENCIES)
    probe = dependencies[INTEGRATION_OIDC]
    dependencies[INTEGRATION_OIDC] = OptionalDependencyProbe(
        dependency_id=probe.dependency_id,
        distribution=probe.distribution,
        import_path=probe.import_path,
        optional_dependency=cast("OptionalDependency", _Missing()),
    )
    monkeypatch.setattr(governance_deps, "_GOVERNANCE_DEPENDENCIES", dependencies)
    private, jwk = _key("key-1")
    provider.keys = [jwk]
    edge = _edge(provider)
    status, _, body = _call(
        edge,
        "GET",
        "/tables",
        query="purpose=research",
        authorization="Bearer " + _token(private, "key-1", provider.base),
    )
    assert status == "503 Service Unavailable"
    assert body == {"error": "identity_provider_unavailable"}
