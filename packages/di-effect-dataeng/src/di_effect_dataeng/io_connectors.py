"""IO connector helpers for data platform pipelines."""

# ============================================================================
# Imports
# ============================================================================

import json
import random
import time
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request
from urllib.request import urlopen

from di_effect_core.normalize import normalize_non_empty_str
from di_effect_dataeng import io_connectors_rdbms
from di_effect_dataeng.binlog import BINLOG_SEQ_MULTIPLIER
from di_effect_dataeng.binlog import binlog_events_to_cdc
from di_effect_dataeng.binlog import read_binlog_jsonl
from di_effect_dataeng.csv_utils import read_csv_rows
from di_effect_dataeng.csv_utils import write_csv_rows
from di_effect_dataeng.io_connectors_base import _coerce_bytes
from di_effect_dataeng.io_connectors_base import _count_rows
from di_effect_dataeng.io_connectors_base import _merge_ddb_params
from di_effect_dataeng.io_connectors_base import _resolve_params
from di_effect_dataeng.io_connectors_base import _resolve_path
from di_effect_dataeng.io_connectors_base import _write_jsonl
from di_effect_dataeng.io_connectors_ftp import read_ftp_object
from di_effect_dataeng.io_connectors_rdbms import read_rdbms_source
from di_effect_dataeng.io_connectors_rdbms import write_rdbms_sink
from di_effect_dataeng.io_connectors_registry import register_api_io
from di_effect_dataeng.io_connectors_registry import register_binlog_io
from di_effect_dataeng.io_connectors_registry import register_dolphindb_io
from di_effect_dataeng.io_connectors_registry import register_duckdb_io
from di_effect_dataeng.io_connectors_registry import register_file_io
from di_effect_dataeng.io_connectors_registry import register_object_store_io
from di_effect_dataeng.io_connectors_registry import register_rdbms_io
from di_effect_dataeng.io_connectors_registry import register_redis_snapshot_io
from di_effect_dataframe.io import read_feather
from di_effect_dataframe.io import read_parquet
from di_effect_dataframe.io import write_csv
from di_effect_dataframe.io import write_feather
from di_effect_dataframe.io import write_parquet
from di_effect_db.dolphindb import DolphinDbClient
from di_effect_db.duckdb import create_duckdb_connection

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'read_api_source',
    'read_binlog_source',
    'read_dolphindb_source',
    'read_duckdb_source',
    'read_file_source',
    'register_api_io',
    'register_dolphindb_io',
    'register_binlog_io',
    'register_duckdb_io',
    'register_file_io',
    'register_object_store_io',
    'register_rdbms_io',
    'register_redis_snapshot_io',
    'write_file_sink',
    'write_duckdb_sink',
    'read_ftp_object',
    'read_rdbms_source',
    'write_rdbms_sink',
    'create_duckdb_connection',
]

# ============================================================================
# Public API
# ============================================================================


def read_duckdb_source(
    metadata: Mapping[str, object],
    *,
    module: Optional[object] = None,
) -> object:
    """Read rows from a DuckDB source."""
    return io_connectors_rdbms.read_duckdb_source(
        metadata,
        module=module,
        connection_factory=create_duckdb_connection,
    )


def write_duckdb_sink(
    metadata: Mapping[str, object],
    rows: object,
    *,
    module: Optional[object] = None,
) -> object:
    """Write rows to a DuckDB sink."""
    return io_connectors_rdbms.write_duckdb_sink(
        metadata,
        rows,
        module=module,
        connection_factory=create_duckdb_connection,
    )


def read_binlog_source(metadata: Mapping[str, object]) -> List[Dict[str, object]]:
    """Read binlog JSONL rows and normalize to CDC events."""
    path = Path(_resolve_path(metadata, 'source.path'))
    fmt = normalize_non_empty_str(metadata.get('source.format'), field='source.format', lower=True)
    if fmt not in ('jsonl', 'binlog-jsonl'):
        raise ValueError('binlog source requires source.format=jsonl or binlog-jsonl')
    params = _resolve_params(metadata, 'source.params')
    pk_spec = metadata.get('source.pk') or params.get('pk')
    encoding = str(params.get('encoding') or 'utf-8')
    ingest_lag_s = _coerce_int(params.get('binlog.ingest_lag_s'), default=1)
    seq_multiplier = _coerce_int(
        params.get('binlog.seq_multiplier'),
        default=BINLOG_SEQ_MULTIPLIER,
    )
    events = read_binlog_jsonl(path, encoding=encoding)
    return binlog_events_to_cdc(
        events,
        pk_spec=pk_spec,
        ingest_lag_s=ingest_lag_s,
        seq_multiplier=seq_multiplier,
    )


def read_file_source(
    metadata: Mapping[str, object],
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    arrow_module: Optional[object] = None,
) -> object:
    """Read a local file source based on source.format."""
    path = Path(_resolve_path(metadata, 'source.path'))
    fmt = normalize_non_empty_str(metadata.get('source.format'), field='source.format', lower=True)
    params = _resolve_params(metadata, 'source.params')
    encoding = str(params.get('encoding') or 'utf-8')
    infer_types = bool(params.get('infer_types', False))

    if fmt == 'csv':
        return read_csv_rows(path, infer_types=infer_types, encoding=encoding, params=params)
    if fmt == 'json':
        payload = json.loads(path.read_text(encoding=encoding))
        return list(payload) if isinstance(payload, list) else payload
    if fmt == 'jsonl':
        rows = []
        with path.open('r', encoding=encoding) as handle:
            for line in handle:
                line_value = line.strip()
                if not line_value:
                    continue
                rows.append(json.loads(line_value))
        return rows
    if fmt == 'parquet':
        return read_parquet(
            str(path),
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )
    if fmt == 'feather':
        return read_feather(
            str(path),
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )
    if fmt == 'binlog-jsonl':
        return read_file_source(
            {**metadata, 'source.format': 'jsonl'},
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )
    raise ValueError('unsupported source.format for file source')


def read_api_source(metadata: Mapping[str, object]) -> object:  # noqa: C901, PLR0912, PLR0915
    """Read payloads from an HTTP API source."""
    url = metadata.get('source.url') or metadata.get('source.uri')
    if not url:
        raise ValueError('source.url is required for api source')
    params = _resolve_params(metadata, 'source.params')
    method = str(params.pop('method', 'GET')).upper()
    headers = params.pop('headers', None)
    timeout = params.pop('timeout_s', None)
    encoding = str(params.get('encoding') or 'utf-8')
    query = params.pop('query', None) or params.pop('params', None)
    attempts = _coerce_int(
        metadata.get('source.retry.attempts') or params.pop('retry.attempts', 1),
        default=1,
    )
    wait_s = _coerce_float(metadata.get('source.retry.wait_s') or params.pop('retry.wait_s', 0.0))
    backoff = _coerce_float(
        metadata.get('source.retry.backoff') or params.pop('retry.backoff', 2.0)
    )
    max_wait_s = _coerce_float(
        metadata.get('source.retry.max_wait_s') or params.pop('retry.max_wait_s', wait_s)
    )
    jitter_s = _coerce_float(
        metadata.get('source.retry.jitter_s') or params.pop('retry.jitter_s', 0.0)
    )
    retry_status = metadata.get('source.retry.on_status') or params.pop('retry.on_status', None)
    if retry_status is None:
        status_set = {429, 500, 502, 503, 504}
    elif isinstance(retry_status, (list, tuple, set)):
        status_set = {_coerce_int(item, default=0) for item in retry_status if item is not None}
    elif isinstance(retry_status, str):
        status_set = {
            _coerce_int(item.strip(), default=0)
            for item in retry_status.split(',')
            if item.strip().isdigit()
        }
    else:
        status_set = {_coerce_int(retry_status, default=0)}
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
                body = _coerce_bytes(raw_body)
    attempts = max(attempts, 1)
    attempt = 0
    last_error: Optional[Exception] = None
    while attempt < attempts:
        attempt += 1
        try:
            request = Request(str(url), data=body, method=method)
            if headers is not None:
                if not isinstance(headers, Mapping):
                    raise TypeError('source.params.headers must be a mapping')
                for key, value in headers.items():
                    request.add_header(str(key), str(value))
            timeout_value = _coerce_float(timeout) if timeout is not None else None
            with urlopen(request, timeout=timeout_value) as response:
                payload = response.read()
            last_error = None
            break
        except HTTPError as exc:
            last_error = exc
            if exc.code not in status_set or attempt >= attempts:
                raise
        except URLError as exc:
            last_error = exc
            if attempt >= attempts:
                raise
        except (
            OSError,
            RuntimeError,
            TypeError,
            ValueError,
        ) as exc:  # pragma: no cover - safety net
            last_error = exc
            if attempt >= attempts:
                raise
        if wait_s > 0:
            delay = min(max_wait_s, wait_s * (backoff ** max(attempt - 1, 0)))
            if jitter_s > 0:
                delay += random.random() * jitter_s
            time.sleep(delay)
    if last_error is not None:
        raise last_error
    fmt = metadata.get('source.format') or params.get('format')
    if fmt:
        fmt_key = normalize_non_empty_str(fmt, field='source.format', lower=True)
        if fmt_key in ('text', 'txt'):
            return payload.decode(encoding)
        if fmt_key == 'json':
            return json.loads(payload.decode(encoding))
    return payload


def write_file_sink(
    metadata: Mapping[str, object],
    data: object,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    arrow_module: Optional[object] = None,
) -> object:
    """Write to a local file sink based on sink.format."""
    path = Path(_resolve_path(metadata, 'sink.path'))
    fmt = normalize_non_empty_str(metadata.get('sink.format'), field='sink.format', lower=True)
    params = _resolve_params(metadata, 'sink.params')
    encoding = str(params.get('encoding') or 'utf-8')

    if isinstance(data, (bytes, bytearray, memoryview)):
        payload = _coerce_bytes(data)
        path.write_bytes(payload)
        return len(payload)
    if isinstance(data, str):
        path.write_text(data, encoding=encoding)
        return len(data.encode(encoding))

    if fmt == 'csv':
        if isinstance(data, (list, tuple)) and data and isinstance(data[0], Mapping):
            write_csv_rows(path, data, encoding=encoding, params=params)
            return len(data)
        return write_csv(data, str(path), pandas_module=pandas_module, polars_module=polars_module)
    if fmt == 'json':
        path.write_text(json.dumps(data, indent=2), encoding=encoding)
        return _count_rows(data) or 1
    if fmt == 'jsonl':
        if isinstance(data, (list, tuple)) and data and isinstance(data[0], Mapping):
            _write_jsonl(path, data, encoding=encoding)
            return len(data)
        raise ValueError('jsonl sink expects a list of mappings')
    if fmt == 'parquet':
        return write_parquet(
            data,
            str(path),
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )
    if fmt == 'feather':
        return write_feather(
            data,
            str(path),
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )
    raise ValueError('unsupported sink.format for file sink')


def read_dolphindb_source(
    metadata: Mapping[str, object],
    *,
    client: Optional[DolphinDbClient] = None,
) -> object:
    """Read from DolphinDB via a script path and client."""
    script_path = metadata.get('ddb.script.path') or metadata.get('source.script.path')
    params = (
        _resolve_params(metadata, 'ddb.params')
        if 'ddb.params' in metadata
        else _resolve_params(metadata, 'source.params')
    )
    params = _merge_ddb_params(metadata, params)
    if client is None:
        raise ValueError('dolphindb source requires client')
    if not script_path:
        raise ValueError('dolphindb source requires ddb.script.path')
    return client.run_script(str(script_path), params)


# ============================================================================
# Private Helpers
# ============================================================================


def _coerce_int(value: object, default: int) -> int:
    if value is None:
        return default
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return default
    return default


def _coerce_float(value: object) -> float:
    if value is None:
        return 0.0
    if isinstance(value, bool):
        return float(int(value))
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return 0.0
    return float(str(value))
