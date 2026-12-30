"""HTTP edge that authenticates a bearer access token and serves the read gateway.

Responsibility: fetch and cache the identity provider's discovery document and JWKS, verify the
request's bearer token with `TokenVerifier`, and serve the read gateway's table listing and read
admission over a stdlib WSGI app.
Usage: serve `GatewayEdge(issuer, audience, gateway)` behind any WSGI server; `GET /tables`
lists the visible candidate tables for a purpose and `POST /read` admits one read.
Boundary: authentication and request dispatch only; the token checks stay in `TokenVerifier`,
the authorization decision stays in `AgentReadGateway`, and the edge executes no query.
"""

# ============================================================================
# Imports
# ============================================================================

import http.client
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Sequence
from http import HTTPStatus
from typing import Any
from typing import Protocol

from attrs import field
from attrs import frozen

from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_governance.identity.claims import DEFAULT_CLAIM_CONTRACT
from di_effect_governance.identity.claims import ClaimContract
from di_effect_governance.identity.principals import Principal
from di_effect_governance.identity.token_verification import TokenVerificationError
from di_effect_governance.identity.token_verification import TokenVerifier
from di_effect_governance.identity.token_verification import UnknownSigningKeyError
from di_effect_governance.policy.gateway import AccessDeniedError
from di_effect_governance.policy.gateway import AgentReadGateway

# ============================================================================
# Types and Constants
# ============================================================================

__all__ = ("GatewayEdge",)

_Environ = dict[str, Any]
_ExcInfo = tuple[object, object, object] | None
_Write = Callable[[bytes], object]
_MAX_BODY_BYTES = 1_048_576


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse redirects so a provider fetch cannot leave the URL discovery named."""

    def redirect_request(self, *_args: object, **_kwargs: object) -> None:
        return None


_OPENER = urllib.request.build_opener(_NoRedirectHandler())


class _StartResponse(Protocol):
    """WSGI start_response callback shape."""

    def __call__(
        self, status: str, headers: list[tuple[str, str]], exc_info: _ExcInfo = None
    ) -> _Write:
        """Start one WSGI response and return an optional body writer."""


class _UnauthorizedError(Exception):
    """The request carries no valid bearer token."""


class _ProviderUnavailableError(Exception):
    """The identity provider's discovery document or JWKS could not be used."""


# ============================================================================
# Public API
# ============================================================================


@frozen
class GatewayEdge:
    """WSGI edge that verifies bearer tokens and serves the read gateway's endpoints."""

    issuer: str
    audience: str
    gateway: AgentReadGateway
    algorithms: Sequence[str] = ("RS256",)
    leeway: float = 0.0
    contract: ClaimContract = DEFAULT_CLAIM_CONTRACT
    ttl: float = 3600.0
    refresh_cooldown: float = 30.0
    timeout: float = 10.0
    clock: Callable[[], float] = time.monotonic
    _lock: threading.Lock = field(init=False, factory=threading.Lock)
    _verifier: TokenVerifier | None = field(init=False, default=None)
    _fetched_at: float = field(init=False, default=0.0)
    _attempted_at: float | None = field(init=False, default=None)

    def __attrs_post_init__(self) -> None:
        """Refuse an issuer or audience that could not reach or find the provider."""
        if not isinstance(self.issuer, str) or not self.issuer.strip():
            raise ValueError("issuer must be a non-empty string")
        issuer = self.issuer.strip().rstrip("/")
        if urllib.parse.urlparse(issuer).scheme not in ("http", "https"):
            raise ValueError(f"issuer must use http or https: {self.issuer!r}")
        object.__setattr__(self, "issuer", issuer)
        if not isinstance(self.audience, str) or not self.audience.strip():
            raise ValueError("audience must be a non-empty string")
        if self.ttl < 0 or self.refresh_cooldown < 0:
            raise ValueError("ttl and refresh_cooldown must not be negative")

    def __call__(self, environ: _Environ, start_response: _StartResponse) -> Iterable[bytes]:
        """Serve the edge's `/tables` and `/read` paths."""
        path = environ.get("PATH_INFO", "")
        method = environ.get("REQUEST_METHOD", "GET")
        if path not in ("/tables", "/read"):
            return _respond(start_response, HTTPStatus.NOT_FOUND, {"error": "not_found"})
        allowed = "GET" if path == "/tables" else "POST"
        if method != allowed:
            return _respond(
                start_response,
                HTTPStatus.METHOD_NOT_ALLOWED,
                {"error": "method_not_allowed"},
                [("Allow", allowed)],
            )
        try:
            principal = self._principal(environ)
        except _UnauthorizedError:
            return _respond(
                start_response,
                HTTPStatus.UNAUTHORIZED,
                {"error": "unauthorized"},
                [("WWW-Authenticate", "Bearer")],
            )
        except _ProviderUnavailableError:
            return _respond(
                start_response,
                HTTPStatus.SERVICE_UNAVAILABLE,
                {"error": "identity_provider_unavailable"},
            )
        if path == "/tables":
            return self._tables(environ, principal, start_response)
        return self._read(environ, principal, start_response)

    def _tables(
        self, environ: _Environ, principal: Principal, start_response: _StartResponse
    ) -> Iterable[bytes]:
        """List the candidate tables the authenticated principal may discover or read."""
        query = urllib.parse.parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=True)
        purposes = query.get("purpose", [])
        if len(purposes) != 1 or not purposes[0].strip():
            return _respond(
                start_response,
                HTTPStatus.BAD_REQUEST,
                {
                    "error": "invalid_request",
                    "detail": "query parameter purpose must be given",
                },
            )
        try:
            tables = self.gateway.visible_tables(
                principal,
                purpose=purposes[0],
                candidates=tuple(query.get("candidate", [])),
            )
        except ValueError as exc:
            return _respond(
                start_response,
                HTTPStatus.BAD_REQUEST,
                {"error": "invalid_request", "detail": str(exc)},
            )
        return _respond(start_response, HTTPStatus.OK, {"tables": list(tables)})

    def _read(
        self, environ: _Environ, principal: Principal, start_response: _StartResponse
    ) -> Iterable[bytes]:
        """Admit one gateway read for the authenticated principal."""
        try:
            length = int(environ.get("CONTENT_LENGTH") or 0)
        except TypeError, ValueError:
            length = -1
        if length < 0:
            return _respond(
                start_response,
                HTTPStatus.BAD_REQUEST,
                {
                    "error": "invalid_request",
                    "detail": "Content-Length must be a non-negative integer",
                },
            )
        if length > _MAX_BODY_BYTES:
            return _respond(
                start_response, HTTPStatus.CONTENT_TOO_LARGE, {"error": "payload_too_large"}
            )
        try:
            payload = json.loads(environ["wsgi.input"].read(length).decode("utf-8"))
        except TypeError, ValueError, UnicodeDecodeError, KeyError:
            payload = None
        if not isinstance(payload, dict) or not all(
            isinstance(payload.get(name), str) for name in ("table", "purpose")
        ):
            return _respond(
                start_response,
                HTTPStatus.BAD_REQUEST,
                {
                    "error": "invalid_request",
                    "detail": "body must be a JSON object with table and purpose",
                },
            )
        read_mode = payload.get("read_mode", "final")
        if not isinstance(read_mode, str):
            return _respond(
                start_response,
                HTTPStatus.BAD_REQUEST,
                {"error": "invalid_request", "detail": "read_mode must be a string"},
            )
        try:
            admitted = self.gateway.read(
                principal,
                table=payload["table"],
                purpose=payload["purpose"],
                read_mode=read_mode,
                direct_bucket_uri=payload.get("direct_bucket_uri"),
            )
        except AccessDeniedError as exc:
            return _respond(
                start_response,
                HTTPStatus.FORBIDDEN,
                {"error": "access_denied", "detail": str(exc)},
            )
        except ValueError as exc:
            return _respond(
                start_response,
                HTTPStatus.BAD_REQUEST,
                {"error": "invalid_request", "detail": str(exc)},
            )
        except OSError:
            return _respond(
                start_response,
                HTTPStatus.SERVICE_UNAVAILABLE,
                {"error": "audit_unavailable"},
            )
        return _respond(
            start_response,
            HTTPStatus.OK,
            {
                "table": admitted.table,
                "read_mode": admitted.read_mode,
                "purpose": admitted.purpose,
                "policy_version": admitted.policy_version,
            },
        )

    def _principal(self, environ: _Environ) -> Principal:
        """Return the principal of the request's bearer token."""
        token = _bearer(environ)
        verifier = self._current_verifier()
        try:
            return verifier.principal(token)
        except UnknownSigningKeyError:
            if not self._refresh_for_rotation(verifier):
                raise _UnauthorizedError from None
            try:
                return self._current_verifier().principal(token)
            except TokenVerificationError:
                raise _UnauthorizedError from None
        except TokenVerificationError:
            raise _UnauthorizedError from None
        except DependencyError:
            raise _ProviderUnavailableError from None

    def _current_verifier(self) -> TokenVerifier:
        """Return the verifier for the cached key set, reloading it when expired."""
        with self._lock:
            now = self.clock()
            if self._verifier is not None and now - self._fetched_at < self.ttl:
                return self._verifier
            if self._attempted_at is None or now - self._attempted_at >= self.refresh_cooldown:
                try:
                    self._load_keys(now)
                except _ProviderUnavailableError:
                    if self._verifier is None:
                        raise
            verifier = self._verifier
            if verifier is None:
                raise _ProviderUnavailableError
            return verifier

    def _refresh_for_rotation(self, stale: TokenVerifier) -> bool:
        """Reload the key set for an unknown token key id, at most once per cooldown."""
        with self._lock:
            if self._verifier is not stale:
                return True
            now = self.clock()
            if self._attempted_at is not None and now - self._attempted_at < self.refresh_cooldown:
                return False
            try:
                self._load_keys(now)
            except _ProviderUnavailableError:
                return False
            return True

    def _load_keys(self, now: float) -> None:
        """Fetch discovery and JWKS and replace the verifier, or raise provider unavailable."""
        object.__setattr__(self, "_attempted_at", now)
        try:
            keys = self._fetch_keys()
            verifier = TokenVerifier(
                issuer=self.issuer,
                audience=self.audience,
                keys=keys,
                algorithms=self.algorithms,
                leeway=self.leeway,
                contract=self.contract,
            )
        except ValueError as exc:
            raise _ProviderUnavailableError(str(exc)) from exc
        object.__setattr__(self, "_verifier", verifier)
        object.__setattr__(self, "_fetched_at", now)

    def _fetch_keys(self) -> list[dict[str, object]]:
        """Return the provider's JWKS keys named by its discovery document."""
        discovery = self._get_json(f"{self.issuer}/.well-known/openid-configuration")
        if not isinstance(discovery, dict) or discovery.get("issuer") != self.issuer:
            raise _ProviderUnavailableError(
                "discovery document does not name the configured issuer"
            )
        jwks_uri = discovery.get("jwks_uri")
        if not isinstance(jwks_uri, str) or not jwks_uri:
            raise _ProviderUnavailableError("discovery document carries no jwks_uri")
        if (
            urllib.parse.urlparse(self.issuer).scheme == "https"
            and urllib.parse.urlparse(jwks_uri).scheme != "https"
        ):
            raise _ProviderUnavailableError("an https issuer must name an https jwks_uri")
        document = self._get_json(jwks_uri)
        keys = document.get("keys") if isinstance(document, dict) else None
        if not isinstance(keys, list) or not keys:
            raise _ProviderUnavailableError("JWKS document carries no keys")
        result: list[dict[str, object]] = []
        for key in keys:
            if not isinstance(key, dict):
                raise _ProviderUnavailableError("JWKS document carries a non-object key")
            result.append(key)
        return result

    def _get_json(self, url: str) -> object:
        """Fetch one JSON document from an http or https URL, or raise provider unavailable."""
        if urllib.parse.urlparse(url).scheme not in ("http", "https"):
            raise _ProviderUnavailableError(f"provider URL must use http or https: {url!r}")
        request = urllib.request.Request(  # noqa: S310
            url, headers={"Accept": "application/json"}, method="GET"
        )
        try:
            with _OPENER.open(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            error.close()
            raise _ProviderUnavailableError(f"provider answered {error.code}") from error
        except (
            urllib.error.URLError,
            http.client.HTTPException,
            TimeoutError,
            OSError,
            UnicodeDecodeError,
            ValueError,
        ) as exc:
            raise _ProviderUnavailableError(str(exc)) from exc


# ============================================================================
# Private Helpers
# ============================================================================


def _bearer(environ: _Environ) -> str:
    """Return the bearer token of the Authorization header, or refuse the request."""
    header = environ.get("HTTP_AUTHORIZATION")
    if not isinstance(header, str):
        raise _UnauthorizedError
    scheme, _, token = header.strip().partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        raise _UnauthorizedError
    return token


def _respond(
    start_response: _StartResponse,
    status: HTTPStatus | int,
    payload: object,
    headers: Sequence[tuple[str, str]] = (),
) -> Iterable[bytes]:
    body = json.dumps(payload).encode("utf-8")
    code = int(status)
    try:
        reason = HTTPStatus(code).phrase
    except ValueError:
        reason = ""
    response_headers = [
        ("Content-Type", "application/json"),
        ("Content-Length", str(len(body))),
        *headers,
    ]
    start_response(f"{code} {reason}".strip(), response_headers)
    return (body,)
