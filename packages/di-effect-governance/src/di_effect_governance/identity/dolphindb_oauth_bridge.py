"""DolphinDB OAuth 2.0 bridge.

Responsibility: add the scope DolphinDB's client-credentials login omits to the identity
provider's token request, and forward DolphinDB's token and userinfo calls with their headers.
Usage: point DolphinDB oauthTokenUri at the bridge path /token and oauthUserUri at /userinfo.
Boundary: HTTP forwarding only; it makes no authorization decision and logs no request body.
"""

# ============================================================================
# Imports
# ============================================================================

import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from collections.abc import Iterable
from http import HTTPStatus
from typing import Any
from typing import Protocol

from attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

__all__ = ("DEFAULT_DOLPHINDB_SCOPE", "DolphinDBOAuthBridge")

DEFAULT_DOLPHINDB_SCOPE = "openid profile urn:zitadel:iam:user:resourceowner"

_Environ = dict[str, Any]
_ExcInfo = tuple[object, object, object] | None
_Write = Callable[[bytes], object]


class _StartResponse(Protocol):
    """WSGI start_response callback shape."""

    def __call__(
        self, status: str, headers: list[tuple[str, str]], exc_info: _ExcInfo = None
    ) -> _Write:
        """Start one WSGI response and return an optional body writer."""


# ============================================================================
# Public API
# ============================================================================


@frozen
class DolphinDBOAuthBridge:
    """WSGI bridge that adds a scope to DolphinDB token requests and forwards userinfo."""

    token_url: str
    userinfo_url: str
    scope: str = DEFAULT_DOLPHINDB_SCOPE
    timeout: float = 10.0

    def __call__(self, environ: _Environ, start_response: _StartResponse) -> Iterable[bytes]:
        """Serve the bridge's token and userinfo paths."""
        path = environ.get("PATH_INFO", "")
        method = environ.get("REQUEST_METHOD", "GET")
        if path == "/token" and method == "POST":
            return self._token(environ, start_response)
        if path == "/userinfo" and method == "GET":
            return self._userinfo(environ, start_response)
        if path in ("/token", "/userinfo"):
            return _respond(
                start_response,
                HTTPStatus.METHOD_NOT_ALLOWED,
                b'{"error":"method_not_allowed"}',
            )
        return _respond(start_response, HTTPStatus.NOT_FOUND, b'{"error":"not_found"}')

    def _token(self, environ: _Environ, start_response: _StartResponse) -> Iterable[bytes]:
        """Forward a token request, adding the configured scope when the request has none."""
        length = int(environ.get("CONTENT_LENGTH") or 0)
        body = environ["wsgi.input"].read(length).decode("utf-8")
        fields = urllib.parse.parse_qsl(body, keep_blank_values=True)
        if not any(name == "scope" and value.strip() for name, value in fields):
            fields.append(("scope", self.scope))
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        authorization = environ.get("HTTP_AUTHORIZATION")
        if authorization:
            headers["Authorization"] = authorization
        request = urllib.request.Request(  # noqa: S310
            _http_url(self.token_url),
            data=urllib.parse.urlencode(fields).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        return self._forward(request, start_response)

    def _userinfo(self, environ: _Environ, start_response: _StartResponse) -> Iterable[bytes]:
        """Forward a userinfo request with the bearer token DolphinDB sends."""
        headers = {"Accept": "application/json"}
        authorization = environ.get("HTTP_AUTHORIZATION")
        if authorization:
            headers["Authorization"] = authorization
        request = urllib.request.Request(  # noqa: S310
            _http_url(self.userinfo_url), headers=headers, method="GET"
        )
        return self._forward(request, start_response)

    def _forward(
        self, request: urllib.request.Request, start_response: _StartResponse
    ) -> Iterable[bytes]:
        result = _upstream(request, self.timeout)
        if result is None:
            return _respond(
                start_response, HTTPStatus.BAD_GATEWAY, b'{"error":"upstream_unavailable"}'
            )
        status, content_type, body = result
        return _respond(start_response, status, body, content_type)


# ============================================================================
# Private Helpers
# ============================================================================


def _respond(
    start_response: _StartResponse,
    status: HTTPStatus | int,
    body: bytes,
    content_type: str = "application/json",
) -> Iterable[bytes]:
    code = int(status)
    try:
        reason = HTTPStatus(code).phrase
    except ValueError:
        reason = ""
    headers = [("Content-Type", content_type), ("Content-Length", str(len(body)))]
    start_response(f"{code} {reason}".strip(), headers)
    return (body,)


def _http_url(url: str) -> str:
    """Refuse any URL that is not HTTP or HTTPS before opening it."""
    if urllib.parse.urlparse(url).scheme not in ("http", "https"):
        raise ValueError(f"upstream URL must use http or https: {url!r}")
    return url


def _upstream(request: urllib.request.Request, timeout: float) -> tuple[int, str, bytes] | None:
    """Send one upstream request and return status, content type and body, or None on failure."""
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            return response.status, response.headers.get_content_type(), response.read()
    except urllib.error.HTTPError as error:
        try:
            return error.code, error.headers.get_content_type(), error.read()
        finally:
            error.close()
    except urllib.error.URLError, TimeoutError, OSError:
        return None
