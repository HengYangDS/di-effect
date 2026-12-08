"""HTTP request helpers for di-effect (standard-library urllib or optional httpx).

Responsibility: Send one HTTP request through urllib or httpx and return the response body.
Usage: Import to send a request; a caller that retries catches `HttpStatusError` and the errors of
`http_network_errors`, and calls `HttpStatusError.close` on each error it discards.
Boundary: One request, no retry, no session or authentication management, no payload decoding.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from urllib.error import HTTPError
from urllib.request import Request
from urllib.request import urlopen

from di_effect_adapters.integrations.dependencies import require_adapter_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_HTTPX
from di_effect_adapters.storage.object_store import coerce_object_payload_bytes

# ============================================================================
# Types and Constants
# ============================================================================

_HTTP_ERROR_STATUS_MIN = 400
_HTTPX_NETWORK_ERRORS = ("NetworkError", "TimeoutException", "RemoteProtocolError", "ProxyError")
_TRANSPORTS = ("urllib", "httpx")

# ============================================================================
# Public API
# ============================================================================


class HttpStatusError(Exception):
    """A response whose status is 400 or more; for urllib, its cause is urllib's `HTTPError`."""

    def __init__(self, status_code: int) -> None:
        """Keep the status code of the response."""
        super().__init__(f"http status {status_code}")
        self.status_code = status_code

    def close(self) -> None:
        """Release the response that caused this error, when the transport keeps one (urllib).

        A caller that discards the error closes it; one that raises the cause on leaves it open, so
        that its own caller may still read the body.
        """
        if isinstance(self.__cause__, HTTPError):
            self.__cause__.close()


def send_http_request(
    method: str,
    url: str,
    *,
    headers: Mapping[str, object] | None = None,
    body: bytes | None = None,
    timeout: float | None = None,
    transport: str = "urllib",
    httpx_module: object | None = None,
) -> bytes:
    """Send one request and return the response body.

    A status of 400 or more raises `HttpStatusError`.
    """
    if _transport(transport) == "httpx":
        return _send_with_httpx(
            method, url, headers=headers, body=body, timeout=timeout, httpx_module=httpx_module
        )
    request = Request(url, data=body, method=method)  # noqa: S310
    for key, value in (headers or {}).items():
        request.add_header(str(key), str(value))
    try:
        with urlopen(request, timeout=timeout) as response:  # nosec B310  # noqa: S310
            return response.read()
    except HTTPError as exc:
        raise HttpStatusError(exc.code) from exc


def http_network_errors(
    *,
    transport: str = "urllib",
    httpx_module: object | None = None,
) -> tuple[type[Exception], ...]:
    """Return the network error types of a transport: `OSError`, and httpx's own for httpx."""
    if _transport(transport) == "urllib":
        return (OSError,)
    httpx = _httpx(httpx_module)
    return (
        OSError,
        *(
            error_type
            for name in _HTTPX_NETWORK_ERRORS
            if isinstance(error_type := getattr(httpx, name, None), type)
            and issubclass(error_type, Exception)
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _transport(transport: str) -> str:
    """Return the transport name, refusing one that is not supported."""
    if transport not in _TRANSPORTS:
        message = f"http transport must be urllib or httpx, not {transport!r}"
        raise ValueError(message)
    return transport


def _httpx(module: object | None) -> object:
    """Return the given httpx module, or the installed one."""
    return require_adapter_dependency(
        DEPENDENCY_HTTPX, feature="httpx", label="httpx", module=module
    )


def _send_with_httpx(
    method: str,
    url: str,
    *,
    headers: Mapping[str, object] | None,
    body: bytes | None,
    timeout: float | None,
    httpx_module: object | None,
) -> bytes:
    """Send one request with httpx's module-level `request`."""
    request = getattr(_httpx(httpx_module), "request", None)
    if not callable(request):
        raise TypeError("httpx request function not found")
    response = request(
        method,
        url,
        headers=dict(headers or {}),
        content=body,
        timeout=timeout,
    )
    status_code = getattr(response, "status_code", None)
    if isinstance(status_code, int) and status_code >= _HTTP_ERROR_STATUS_MIN:
        raise HttpStatusError(status_code)
    content = getattr(response, "content", None)
    if content is None:
        reader = getattr(response, "read", None)
        if not callable(reader):
            raise AttributeError("httpx response content not found")
        content = reader()
    return coerce_object_payload_bytes(content)
