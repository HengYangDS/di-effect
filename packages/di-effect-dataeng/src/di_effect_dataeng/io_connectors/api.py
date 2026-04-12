"""HTTP API connector helpers.

Responsibility: Read payloads from HTTP API sources.
Usage: Use when metadata describes HTTP API sources.
Boundary: No auth/session management or orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import random
import time
from typing import Mapping
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.parse import urlparse
from urllib.request import Request
from urllib.request import urlopen

from di_effect_adapters.object_store import coerce_object_payload_bytes
from di_effect_core.normalize.numbers import normalize_float
from di_effect_core.normalize.numbers import normalize_int
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_dataeng.io_connectors.base import _resolve_params

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'read_api_source',
]

# ============================================================================
# Public API
# ============================================================================


def read_api_source(metadata: Mapping[str, object]) -> object:  # noqa: C901, PLR0912, PLR0915
    """Read payloads from an HTTP API source.

    Args:
        metadata (Mapping[str, object]): Source metadata describing the request and decoding rules.

    Returns:
        object: Response payload decoded according to source metadata.

    Raises:
        HTTPError: If the server returns a non-retryable status or retries are exhausted.
        URLError: If network resolution or connection fails after retries.
        OSError: If the underlying transport fails after retries.
        RuntimeError: If request construction or response handling fails after retries.
        TypeError: If request metadata is structurally invalid.
        ValueError: If the source metadata contains an invalid URL or retry configuration.
    """
    url = metadata.get('source.url') or metadata.get('source.uri')
    if not url:
        raise ValueError('source.url is required for api source')
    parsed_url = urlparse(str(url))
    if parsed_url.scheme and parsed_url.scheme not in ('http', 'https'):
        raise ValueError('source.url must use http or https scheme')
    params = _resolve_params(metadata, 'source.params')
    method = str(params.pop('method', 'GET')).upper()
    headers = params.pop('headers', None)
    timeout = params.pop('timeout_s', None)
    encoding = str(params.get('encoding') or 'utf-8')
    query = params.pop('query', None) or params.pop('params', None)
    attempts = normalize_int(
        metadata.get('source.retry.attempts') or params.pop('retry.attempts', 1),
        default=1,
    )
    wait_s = normalize_float(
        metadata.get('source.retry.wait_s') or params.pop('retry.wait_s', 0.0)
    )
    backoff = normalize_float(
        metadata.get('source.retry.backoff') or params.pop('retry.backoff', 2.0)
    )
    max_wait_s = normalize_float(
        metadata.get('source.retry.max_wait_s') or params.pop('retry.max_wait_s', wait_s)
    )
    jitter_s = normalize_float(
        metadata.get('source.retry.jitter_s') or params.pop('retry.jitter_s', 0.0)
    )
    retry_status = metadata.get('source.retry.on_status') or params.pop('retry.on_status', None)
    if retry_status is None:
        status_set = {429, 500, 502, 503, 504}
    elif isinstance(retry_status, (list, tuple, set)):
        status_set = {normalize_int(item, default=0) for item in retry_status if item is not None}
    elif isinstance(retry_status, str):
        status_set = {
            normalize_int(item.strip(), default=0)
            for item in retry_status.split(',')
            if item.strip().isdigit()
        }
    else:
        status_set = {normalize_int(retry_status, default=0)}
    if query is not None:
        if isinstance(query, Mapping):
            url = f'{url}?{urlencode(query, doseq=True)}'
        else:
            url = f'{url}?{query}'
    body = None
    json_body = params.pop('json', None)
    if json_body is not None:
        body = json.dumps(json_body).encode(encoding)
        if headers is None:
            headers = {}
        if isinstance(headers, Mapping) and 'Content-Type' not in headers:
            headers = dict(headers)
            headers['Content-Type'] = 'application/json'
    else:
        raw_body = params.pop('body', None) or params.pop('data', None)
        if raw_body is not None:
            if isinstance(raw_body, Mapping):
                body = urlencode(raw_body, doseq=True).encode(encoding)
                if headers is None:
                    headers = {}
                if isinstance(headers, Mapping) and 'Content-Type' not in headers:
                    headers = dict(headers)
                    headers['Content-Type'] = 'application/x-www-form-urlencoded'
            else:
                body = coerce_object_payload_bytes(raw_body)
    attempts = max(attempts, 1)
    attempt = 0
    while attempt < attempts:
        attempt += 1
        try:
            request = Request(str(url), data=body, method=method)  # noqa: S310
            if headers is not None:
                if not isinstance(headers, Mapping):
                    raise TypeError('source.params.headers must be a mapping')
                for key, value in headers.items():
                    request.add_header(str(key), str(value))
            timeout_value = normalize_float(timeout) if timeout is not None else None
            with urlopen(request, timeout=timeout_value) as response:  # nosec B310  # noqa: S310
                payload = response.read()
            break
        except HTTPError as exc:
            if exc.code not in status_set or attempt >= attempts:
                raise
        except URLError:
            if attempt >= attempts:
                raise
        except (
            OSError,
            RuntimeError,
            TypeError,
            ValueError,
        ):  # pragma: no cover - safety net
            if attempt >= attempts:
                raise
        if wait_s > 0:
            delay = min(max_wait_s, wait_s * (backoff ** max(attempt - 1, 0)))
            if jitter_s > 0:
                delay += random.random() * jitter_s  # nosec B311  # noqa: S311
            time.sleep(delay)
    fmt = metadata.get('source.format') or params.get('format')
    if fmt:
        fmt_key = normalize_non_empty_str(fmt, field='source.format', lower=True)
        if fmt_key in ('text', 'txt'):
            return payload.decode(encoding)
        if fmt_key == 'json':
            return json.loads(payload.decode(encoding))
    return payload
