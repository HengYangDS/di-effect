"""HTTP API connector helpers.

Responsibility: Read payloads from HTTP API sources.
Usage: Use when metadata describes HTTP API sources.
Boundary: No auth/session management or orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import random
import time
from typing import Mapping
from typing import Optional
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.request import Request
from urllib.request import urlopen

from di_effect_adapters.storage.object_store import coerce_object_payload_bytes
from di_effect_data.io.connectors.network.api.payload import decode_api_payload
from di_effect_data.io.connectors.network.api.plan import HttpRequestPlan
from di_effect_data.io.connectors.network.api.plan import resolve_http_request_plan
from di_effect_data.io.connectors.semantics import CONNECTOR_API
from di_effect_data.runtime.integrations.dependencies import require_data_runtime_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_HTTP_API

# ============================================================================
# Types and Constants
# ============================================================================

_HTTP_ERROR_STATUS_MIN = 400

# ============================================================================
# Public API
# ============================================================================


def read_api_source(
    metadata: Mapping[str, object],
    *,
    httpx_module: Optional[object] = None,
) -> object:
    """Read payloads from an HTTP API source."""
    plan = resolve_http_request_plan(metadata)
    payload = _fetch_api_payload(plan, httpx_module=httpx_module)
    return decode_api_payload(payload, fmt=plan.format, encoding=plan.encoding)


# ============================================================================
# Private Helpers
# ============================================================================


def _fetch_api_payload(plan: HttpRequestPlan, *, httpx_module: Optional[object]) -> bytes:
    """Fetch one API payload using one normalized request plan."""
    for attempt in range(1, plan.attempts + 1):
        try:
            return _fetch_api_payload_attempt(plan, httpx_module=httpx_module, attempt=attempt)
        except HTTPError as exc:
            if _should_stop_status_retry(plan, status_code=exc.code, attempt=attempt):
                raise
        except _HttpStatusRetryError as exc:
            if _should_stop_status_retry(plan, status_code=exc.status_code, attempt=attempt):
                message = f'api request failed with status {exc.status_code}'
                raise RuntimeError(message) from exc
        except URLError:
            if _is_final_attempt(plan, attempt):
                raise
        except (
            OSError,
            RuntimeError,
            TypeError,
            ValueError,
        ):  # pragma: no cover - safety net
            if _is_final_attempt(plan, attempt):
                raise
        _sleep_for_retry(plan, attempt)
    raise RuntimeError('api retry loop exited without a response')


class _HttpStatusRetryError(Exception):
    """Internal retry signal for HTTP transports without urllib exceptions."""

    def __init__(self, status_code: int) -> None:
        super().__init__(f'http status {status_code}')
        self.status_code = status_code


def _fetch_api_payload_attempt(
    plan: HttpRequestPlan,
    *,
    httpx_module: Optional[object],
    attempt: int,
) -> bytes:
    """Fetch one API payload attempt using the selected transport."""
    if plan.transport == 'httpx':
        return _fetch_api_payload_httpx(plan, httpx_module=httpx_module, attempt=attempt)
    return _fetch_api_payload_urllib(plan)


def _fetch_api_payload_urllib(plan: HttpRequestPlan) -> bytes:
    """Fetch one API payload using urllib."""
    request = Request(plan.url, data=plan.body, method=plan.method)  # noqa: S310
    _apply_request_headers(request, plan)
    with urlopen(request, timeout=plan.timeout) as response:  # nosec B310  # noqa: S310
        return response.read()


def _fetch_api_payload_httpx(
    plan: HttpRequestPlan,
    *,
    httpx_module: Optional[object],
    attempt: int,
) -> bytes:
    """Fetch one API payload using httpx when explicitly requested."""
    httpx = require_data_runtime_dependency(
        DEPENDENCY_HTTP_API,
        feature=CONNECTOR_API,
        label='httpx',
        module=httpx_module,
    )
    request = getattr(httpx, 'request', None)
    if not callable(request):
        raise TypeError('httpx request function not found')
    response = request(
        plan.method,
        plan.url,
        headers=dict(plan.headers or {}),
        content=plan.body,
        timeout=plan.timeout,
    )
    status_code = getattr(response, 'status_code', None)
    if isinstance(status_code, int) and status_code >= _HTTP_ERROR_STATUS_MIN:
        if status_code in plan.status_set and attempt < plan.attempts:
            raise _HttpStatusRetryError(status_code)
        message = f'api request failed with status {status_code}'
        raise RuntimeError(message)
    content = getattr(response, 'content', None)
    if content is None:
        reader = getattr(response, 'read', None)
        if not callable(reader):
            raise AttributeError('httpx response content not found')
        content = reader()
    return coerce_object_payload_bytes(content)


def _should_stop_status_retry(
    plan: HttpRequestPlan,
    *,
    status_code: int,
    attempt: int,
) -> bool:
    """Return whether a status-code failure should stop retrying."""
    return status_code not in plan.status_set or _is_final_attempt(plan, attempt)


def _is_final_attempt(plan: HttpRequestPlan, attempt: int) -> bool:
    """Return whether the retry loop is on its final attempt."""
    return attempt >= plan.attempts


def _apply_request_headers(request: Request, plan: HttpRequestPlan) -> None:
    """Apply normalized request headers to one urllib request."""
    if plan.headers is None:
        return
    for key, value in plan.headers.items():
        request.add_header(str(key), str(value))


def _sleep_for_retry(plan: HttpRequestPlan, attempt: int) -> None:
    """Sleep before the next retry when retry wait is enabled."""
    if plan.wait_s <= 0:
        return
    delay = min(plan.max_wait_s, plan.wait_s * (plan.backoff ** max(attempt - 1, 0)))
    if plan.jitter_s > 0:
        delay += random.random() * plan.jitter_s  # nosec B311  # noqa: S311
    time.sleep(delay)
