"""Shared WSGI helpers for the governance HTTP surfaces.

Responsibility: Provide the request/response types, the no-redirect opener and the response
helpers used by the gateway edge and the DolphinDB OAuth bridge.
Usage: Import from the two WSGI apps; not a public API.
Boundary: HTTP response shaping only; no authentication or routing.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import urllib.request
from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Sequence
from http import HTTPStatus
from typing import Any
from typing import Protocol

# ============================================================================
# Types and Constants
# ============================================================================

__all__ = (
    "MAX_BODY_BYTES",
    "NO_REDIRECT_OPENER",
    "Environ",
    "ExcInfo",
    "StartResponse",
    "Write",
    "respond_bytes",
    "respond_json",
)

Environ = dict[str, Any]
ExcInfo = tuple[object, object, object] | None
Write = Callable[[bytes], object]
MAX_BODY_BYTES = 1_048_576


class StartResponse(Protocol):
    """WSGI start_response callback shape."""

    def __call__(
        self, status: str, headers: list[tuple[str, str]], exc_info: ExcInfo = None
    ) -> Write:
        """Start one WSGI response and return an optional body writer."""


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse redirects so a provider fetch cannot leave the URL discovery named."""

    def redirect_request(self, *_args: object, **_kwargs: object) -> None:
        return None


NO_REDIRECT_OPENER = urllib.request.build_opener(_NoRedirectHandler())

# ============================================================================
# Public API
# ============================================================================


def respond_bytes(
    start_response: StartResponse,
    status: HTTPStatus | int,
    body: bytes,
    content_type: str = "application/json",
    headers: Sequence[tuple[str, str]] = (),
) -> Iterable[bytes]:
    """Write one response with its content type, length and extra headers."""
    code = int(status)
    try:
        reason = HTTPStatus(code).phrase
    except ValueError:
        reason = ""
    response_headers = [
        ("Content-Type", content_type),
        ("Content-Length", str(len(body))),
        *headers,
    ]
    start_response(f"{code} {reason}".strip(), response_headers)
    return (body,)


def respond_json(
    start_response: StartResponse,
    status: HTTPStatus | int,
    payload: object,
    headers: Sequence[tuple[str, str]] = (),
) -> Iterable[bytes]:
    """Write one JSON response."""
    return respond_bytes(
        start_response, status, json.dumps(payload).encode("utf-8"), headers=headers
    )
