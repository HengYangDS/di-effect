"""HTTP API connector helpers.

Responsibility: Read payloads from HTTP API sources, retrying as the request plan says.
Usage: Use when metadata describes HTTP API sources.
Boundary: No auth/session management or orchestration; `di_effect_adapters.network.http` sends
each request.
"""

# ============================================================================
# Imports
# ============================================================================

import random
import time
from collections.abc import Mapping

from di_effect_adapters.network.http import HttpStatusError
from di_effect_adapters.network.http import http_network_errors
from di_effect_adapters.network.http import send_http_request
from di_effect_data.io.connectors.network.api.payload import decode_api_payload
from di_effect_data.io.connectors.network.api.plan import HttpRequestPlan
from di_effect_data.io.connectors.network.api.plan import resolve_http_request_plan

# ============================================================================
# Public API
# ============================================================================


def read_api_source(
    metadata: Mapping[str, object],
    *,
    httpx_module: object | None = None,
) -> object:
    """Read payloads from an HTTP API source."""
    plan = resolve_http_request_plan(metadata)
    payload = _fetch_api_payload(plan, httpx_module=httpx_module)
    return decode_api_payload(payload, fmt=plan.format, encoding=plan.encoding)


# ============================================================================
# Private Helpers
# ============================================================================


def _fetch_api_payload(plan: HttpRequestPlan, *, httpx_module: object | None) -> bytes:
    """Fetch one API payload using one normalized request plan."""
    network_errors = http_network_errors(transport=plan.transport, httpx_module=httpx_module)
    terminal: HttpStatusError | None = None
    for attempt in range(1, plan.attempts + 1):
        try:
            return send_http_request(
                plan.method,
                plan.url,
                headers=plan.headers,
                body=plan.body,
                timeout=plan.timeout,
                transport=plan.transport,
                httpx_module=httpx_module,
            )
        except HttpStatusError as exc:
            if _should_stop_status_retry(plan, status_code=exc.status_code, attempt=attempt):
                terminal = exc
                break
            exc.close()
        except network_errors:
            if _is_final_attempt(plan, attempt):
                raise
        _sleep_for_retry(plan, attempt)
    if terminal is None:
        raise RuntimeError("api retry loop exited without a response")
    # Raised outside the handler, so the error gains no context. The transport's own error, which
    # the adapter keeps as the cause (urllib), ends the read as it was; httpx keeps none.
    if terminal.__cause__ is not None:
        raise terminal.__cause__
    message = f"api request failed with status {terminal.status_code}"
    raise RuntimeError(message) from terminal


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


def _sleep_for_retry(plan: HttpRequestPlan, attempt: int) -> None:
    """Sleep before the next retry when retry wait is enabled."""
    if plan.wait_s <= 0:
        return
    delay = min(plan.max_wait_s, plan.wait_s * (plan.backoff ** max(attempt - 1, 0)))
    if plan.jitter_s > 0:
        delay += random.random() * plan.jitter_s  # nosec B311  # noqa: S311
    time.sleep(delay)
