"""HTTP request-plan helpers for API connectors.

Responsibility: Normalize API-source metadata into executable HTTP request plans.
Usage: Import when API connectors need one validated request plan.
Boundary: No network IO or response decoding.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from collections.abc import MutableMapping
from typing import cast
from urllib.parse import urlencode
from urllib.parse import urlparse
from urllib.parse import urlunparse

from attrs import frozen

from di_effect_adapters.storage.object_store import coerce_object_payload_bytes
from di_effect_core.normalize.numbers import normalize_float
from di_effect_core.normalize.numbers import normalize_int
from di_effect_data.io.connectors.access import resolve_params
from di_effect_data.io.connectors.semantics import SOURCE_FORMAT_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_RETRY_ATTEMPTS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_RETRY_BACKOFF_KEY
from di_effect_data.io.connectors.semantics import SOURCE_RETRY_JITTER_S_KEY
from di_effect_data.io.connectors.semantics import SOURCE_RETRY_MAX_WAIT_S_KEY
from di_effect_data.io.connectors.semantics import SOURCE_RETRY_ON_STATUS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_RETRY_WAIT_S_KEY
from di_effect_data.io.connectors.semantics import SOURCE_URI_KEY
from di_effect_data.io.connectors.semantics import SOURCE_URL_KEY
from di_effect_stdlib.interop.headers import find_header_value

# ============================================================================
# Public API
# ============================================================================


@frozen
class HttpRequestPlan:
    """Normalized request plan for one API-source read."""

    url: str
    method: str
    headers: Mapping[str, object] | None
    body: bytes | None
    timeout: float | None
    encoding: str
    format: object
    attempts: int
    wait_s: float
    backoff: float
    max_wait_s: float
    jitter_s: float
    status_set: frozenset[int]
    transport: str


def resolve_http_request_plan(metadata: Mapping[str, object]) -> HttpRequestPlan:
    """Resolve one HTTP request plan from connector metadata."""
    url = metadata.get(SOURCE_URL_KEY) or metadata.get(SOURCE_URI_KEY)
    if not url:
        message = f"{SOURCE_URL_KEY} is required for api source"
        raise ValueError(message)
    _validate_http_url(str(url))
    params = resolve_params(metadata, SOURCE_PARAMS_KEY)
    method = str(params.pop("method", "GET")).upper()
    transport = _resolve_transport(params.pop("transport", "urllib"))
    headers = _resolve_headers(params.pop("headers", None))
    timeout = _resolve_optional_timeout(params.pop("timeout_s", None))
    encoding = str(params.get("encoding") or "utf-8")
    query = params.pop("query", None)
    if query is None:
        query = params.pop("params", None)
    attempts = max(
        normalize_int(
            _resolve_retry_value(metadata, params, SOURCE_RETRY_ATTEMPTS_KEY, 1),
            default=1,
        ),
        1,
    )
    wait_s = normalize_float(_resolve_retry_value(metadata, params, SOURCE_RETRY_WAIT_S_KEY, 0.0))
    backoff = normalize_float(_resolve_retry_value(metadata, params, SOURCE_RETRY_BACKOFF_KEY, 2.0))
    max_wait_s = normalize_float(
        _resolve_retry_value(metadata, params, SOURCE_RETRY_MAX_WAIT_S_KEY, wait_s)
    )
    jitter_s = normalize_float(
        _resolve_retry_value(metadata, params, SOURCE_RETRY_JITTER_S_KEY, 0.0)
    )
    retry_status = _resolve_retry_value(metadata, params, SOURCE_RETRY_ON_STATUS_KEY, None)
    request_url = _append_query_string(str(url), query)
    body, resolved_headers = _resolve_request_body(
        params,
        headers=headers,
        encoding=encoding,
    )
    return HttpRequestPlan(
        url=request_url,
        method=method,
        headers=resolved_headers,
        body=body,
        timeout=timeout,
        encoding=encoding,
        format=metadata.get(SOURCE_FORMAT_KEY) or params.get("format"),
        attempts=attempts,
        wait_s=wait_s,
        backoff=backoff,
        max_wait_s=max_wait_s,
        jitter_s=jitter_s,
        status_set=_build_retry_status_set(retry_status),
        transport=transport,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_retry_value(
    metadata: Mapping[str, object],
    params: MutableMapping[str, object],
    key: str,
    default: object,
) -> object:
    """Resolve retry metadata before parameter defaults, preserving explicit empty values."""
    value = metadata.get(key)
    return value if value is not None else params.pop(key.removeprefix("source."), default)


def _validate_http_url(url: str) -> None:
    """Validate API-source URL scheme."""
    parsed_url = urlparse(url)
    if parsed_url.scheme and parsed_url.scheme not in ("http", "https"):
        message = f"{SOURCE_URL_KEY} must use http or https scheme"
        raise ValueError(message)


def _resolve_headers(value: object) -> Mapping[str, object] | None:
    """Resolve optional request headers."""
    if value is None:
        return None
    if not isinstance(value, MappingABC):
        message = f"{SOURCE_PARAMS_KEY}.headers must be a mapping"
        raise TypeError(message)
    return _string_key_mapping(value)


def _resolve_optional_timeout(value: object) -> float | None:
    """Resolve optional timeout."""
    if value is None:
        return None
    return normalize_float(value)


def _resolve_transport(value: object) -> str:
    """Resolve HTTP transport implementation."""
    transport = str(value or "urllib").strip().lower()
    if transport not in ("urllib", "httpx"):
        message = f"{SOURCE_PARAMS_KEY}.transport must be urllib or httpx"
        raise ValueError(message)
    return transport


def _build_retry_status_set(value: object) -> frozenset[int]:
    """Build retryable HTTP status codes."""
    if value is None:
        return frozenset({429, 500, 502, 503, 504})
    if isinstance(value, (list, tuple, set)):
        return frozenset(normalize_int(item, default=0) for item in value if item is not None)
    if isinstance(value, str):
        return frozenset(
            normalize_int(item.strip(), default=0)
            for item in value.split(",")
            if item.strip().isdigit()
        )
    return frozenset({normalize_int(value, default=0)})


def _append_query_string(url: str, query: object) -> str:
    """Append optional query parameters to one URL."""
    if query is None:
        return url
    encoded = (
        urlencode(_string_key_mapping(query), doseq=True)
        if isinstance(query, MappingABC)
        else str(query)
    )
    parsed = urlparse(url)
    return urlunparse(
        parsed._replace(query="&".join(part for part in (parsed.query, encoded) if part))
    )


def _resolve_request_body(
    params: MutableMapping[str, object],
    *,
    headers: Mapping[str, object] | None,
    encoding: str,
) -> tuple[bytes | None, Mapping[str, object] | None]:
    """Resolve request body bytes and implicit content-type headers."""
    json_body = params.pop("json", None)
    if json_body is not None:
        body = json.dumps(json_body).encode(encoding)
        return body, _with_content_type(headers, "application/json")

    raw_body = params.pop("body", None)
    if raw_body is None:
        raw_body = params.pop("data", None)
    if raw_body is None:
        return None, headers
    if isinstance(raw_body, MappingABC):
        body = urlencode(_string_key_mapping(raw_body), doseq=True).encode(encoding)
        return body, _with_content_type(headers, "application/x-www-form-urlencoded")
    return coerce_object_payload_bytes(raw_body), headers


def _string_key_mapping(value: object) -> dict[str, object]:
    """Return a plain mapping with string keys for HTTP header/query encoders."""
    if not isinstance(value, MappingABC):
        return {}
    return {str(key): item for key, item in value.items()}


def _with_content_type(
    headers: Mapping[str, object] | None,
    content_type: str,
) -> Mapping[str, object]:
    """Return headers with implicit content type when missing."""
    resolved = dict(headers or {})
    if find_header_value(cast("Mapping[object, object]", resolved), "Content-Type") is None:
        resolved["Content-Type"] = content_type
    return resolved
