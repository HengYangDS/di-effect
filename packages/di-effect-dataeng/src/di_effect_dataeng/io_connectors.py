"""IO connector helpers for data platform pipelines."""
import json
import random
import sqlite3
import tempfile
import time
from io import BytesIO
from pathlib import Path
from typing import Any
from typing import Iterable
from typing import List
from typing import Mapping
from typing import MutableMapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.parse import urlparse
from urllib.request import Request
from urllib.request import urlopen

from di_effect_core.normalize import normalize_non_empty_str
from di_effect_data.io_runtime import IOManager
from di_effect_dataframe.io import read_feather
from di_effect_dataframe.io import read_parquet
from di_effect_dataframe.io import write_csv
from di_effect_dataframe.io import write_feather
from di_effect_dataframe.io import write_parquet
from di_effect_db.dolphindb import DolphinDbClient
from di_effect_db.duckdb import create_duckdb_connection
from di_effect_db.redis import read_redis_snapshot
from di_effect_db.sql import SQL_MODE_EXECUTE
from di_effect_db.sql import build_sql_params
from di_effect_db.sql import read_sql_file
from di_effect_db.sql import resolve_sql_mode
from di_effect_db.sql import run_sql_step
from di_effect_db.sqlalchemy import create_sqlalchemy_engine
from di_effect_db.sqlalchemy import create_sqlalchemy_executor
from di_effect_cloud.s3 import read_s3_object
from di_effect_cloud.s3 import write_s3_object
from di_effect_cloud.oss import read_oss_object
from di_effect_cloud.oss import write_oss_object
from di_effect_dataeng.binlog import BINLOG_SEQ_MULTIPLIER
from di_effect_dataeng.binlog import binlog_events_to_cdc
from di_effect_dataeng.binlog import read_binlog_jsonl
from di_effect_dataeng.csv_utils import read_csv_payload
from di_effect_dataeng.csv_utils import read_csv_rows
from di_effect_dataeng.csv_utils import write_csv_payload
from di_effect_dataeng.csv_utils import write_csv_rows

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
]


def _coerce_bytes(value: object) -> bytes:
    if isinstance(value, bytes):
        return value
    if isinstance(value, bytearray):
        return bytes(value)
    if isinstance(value, memoryview):
        return value.tobytes()
    if isinstance(value, str):
        return value.encode('utf-8')
    raise TypeError('payload must be bytes or str')


def _resolve_params(metadata: Mapping[str, object], key: str) -> MutableMapping[str, object]:
    params = metadata.get(key)
    if params is None:
        return {}
    if not isinstance(params, Mapping):
        raise TypeError(f'{key} must be a mapping')
    return dict(params)


def _resolve_path(metadata: Mapping[str, object], key: str) -> str:
    value = metadata.get(key)
    if value is None:
        raise ValueError(f'{key} is required')
    return str(value)


_DDB_PARAM_KEYS = (
    'ddb.database',
    'ddb.target.table',
    'ddb.table.type',
    'ddb.table.partition',
    'ddb.table.options',
    'ddb.plugin.name',
)


def _merge_ddb_params(metadata: Mapping[str, object], params: Mapping[str, object]) -> MutableMapping[str, object]:
    merged = dict(params)
    for key in _DDB_PARAM_KEYS:
        if key in metadata and key not in merged:
            merged[key] = metadata.get(key)
    return merged


def _normalize_rows(rows: object) -> object:
    if not isinstance(rows, (list, tuple)):
        return rows
    normalized = []
    for row in rows:
        if hasattr(row, '_mapping'):
            normalized.append(dict(row._mapping))  # SQLAlchemy rows
        elif isinstance(row, Mapping):
            normalized.append(dict(row))
        else:
            normalized.append(row)
    return normalized


def _write_jsonl(path: Path, rows: Iterable[Mapping[str, object]], *, encoding: str) -> None:
    with path.open('w', encoding=encoding) as handle:
        for row in rows:
            handle.write(json.dumps(row))
            handle.write('\n')


def _count_rows(data: object) -> Optional[int]:
    if isinstance(data, (list, tuple)):
        return len(data)
    return None


def _encode_jsonl(rows: Iterable[Mapping[str, object]], *, encoding: str) -> bytes:
    payload = []
    for row in rows:
        payload.append(json.dumps(row))
    return '\n'.join(payload).encode(encoding)


def read_binlog_source(metadata: Mapping[str, object]) -> List[Mapping[str, object]]:
    """Read binlog JSONL rows and normalize to CDC events."""
    path = Path(_resolve_path(metadata, 'source.path'))
    fmt = normalize_non_empty_str(metadata.get('source.format'), field='source.format', lower=True)
    if fmt not in ('jsonl', 'binlog-jsonl'):
        raise ValueError('binlog source requires source.format=jsonl or binlog-jsonl')
    params = _resolve_params(metadata, 'source.params')
    pk_spec = metadata.get('source.pk') or params.get('pk')
    encoding = str(params.get('encoding') or 'utf-8')
    ingest_lag_s = int(params.get('binlog.ingest_lag_s', 1))
    seq_multiplier = int(params.get('binlog.seq_multiplier', BINLOG_SEQ_MULTIPLIER))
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
                line = line.strip()
                if not line:
                    continue
                rows.append(json.loads(line))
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


def read_api_source(metadata: Mapping[str, object]) -> object:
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
    attempts = int(metadata.get('source.retry.attempts') or params.pop('retry.attempts', 1) or 1)
    wait_s = float(metadata.get('source.retry.wait_s') or params.pop('retry.wait_s', 0.0) or 0.0)
    backoff = float(metadata.get('source.retry.backoff') or params.pop('retry.backoff', 2.0) or 2.0)
    max_wait_s = float(metadata.get('source.retry.max_wait_s') or params.pop('retry.max_wait_s', wait_s) or wait_s)
    jitter_s = float(metadata.get('source.retry.jitter_s') or params.pop('retry.jitter_s', 0.0) or 0.0)
    retry_status = metadata.get('source.retry.on_status') or params.pop('retry.on_status', None)
    if retry_status is None:
        status_set = {429, 500, 502, 503, 504}
    elif isinstance(retry_status, (list, tuple, set)):
        status_set = {int(item) for item in retry_status}
    elif isinstance(retry_status, str):
        status_set = {int(item.strip()) for item in retry_status.split(',') if item.strip().isdigit()}
    else:
        status_set = {int(retry_status)}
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
    if attempts < 1:
        attempts = 1
    attempt = 0
    last_error = None
    while attempt < attempts:
        attempt += 1
        try:
            request = Request(str(url), data=body, method=method)
            if headers is not None:
                if not isinstance(headers, Mapping):
                    raise TypeError('source.params.headers must be a mapping')
                for key, value in headers.items():
                    request.add_header(str(key), str(value))
            if timeout is not None:
                timeout_value = float(timeout)
            else:
                timeout_value = None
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
        except Exception as exc:  # pragma: no cover - safety net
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
    params = _resolve_params(metadata, 'ddb.params') if 'ddb.params' in metadata else _resolve_params(metadata, 'source.params')
    params = _merge_ddb_params(metadata, params)
    if client is None:
        raise ValueError('dolphindb source requires client')
    if not script_path:
        raise ValueError('dolphindb source requires ddb.script.path')
    return client.run_script(str(script_path), params)


def _read_sqlite_rows(
    database: str,
    *,
    table: Optional[str],
    sql_path: Optional[str],
    params: Mapping[str, object],
    mode: str,
) -> object:
    if not database:
        raise ValueError('source.params.database is required for sqlite fallback')
    conn = sqlite3.connect(database)
    cursor = None
    try:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        if sql_path:
            sql_text = read_sql_file(sql_path)
            cursor.execute(sql_text, dict(params))
        else:
            table_name = normalize_non_empty_str(table, field='source.table')
            cursor.execute('SELECT * FROM "{}"'.format(table_name))
        if mode == SQL_MODE_EXECUTE:
            conn.commit()
            return cursor.rowcount
        return [dict(row) for row in cursor.fetchall()]
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def _read_duckdb_rows(
    database: str,
    *,
    table: Optional[str],
    sql_path: Optional[str],
    params: Mapping[str, object],
    mode: str,
    module: Optional[object],
) -> object:
    if not database:
        raise ValueError('source.params.database is required for duckdb source')
    conn = create_duckdb_connection(database, module=module)
    try:
        if sql_path:
            sql_text = read_sql_file(sql_path)
            cursor = conn.execute(sql_text, dict(params))
        else:
            table_name = normalize_non_empty_str(table, field='source.table')
            cursor = conn.execute('SELECT * FROM "{}"'.format(table_name))
        if mode == SQL_MODE_EXECUTE:
            committer = getattr(conn, 'commit', None)
            if callable(committer):
                committer()
            rowcount = getattr(cursor, 'rowcount', None)
            return rowcount if isinstance(rowcount, int) else 0
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        return [dict(zip(columns, row)) for row in rows]
    finally:
        closer = getattr(conn, 'close', None)
        if callable(closer):
            closer()


def read_rdbms_source(
    metadata: Mapping[str, object],
    *,
    executor: Optional[object] = None,
    sqlalchemy_module: Optional[object] = None,
) -> object:
    """Read rows from an RDBMS source using SQLAlchemy or sqlite fallback."""
    params = _resolve_params(metadata, 'source.params')
    sql_path = metadata.get('sql.path')
    table = metadata.get('source.table')
    if not sql_path and not table:
        raise ValueError('source.table or sql.path is required for rdbms source')

    sql_mode = resolve_sql_mode(metadata)
    sql_params = build_sql_params(metadata)

    active_executor = executor
    if active_executor is None:
        url = metadata.get('source.uri') or params.get('url')
        if url:
            engine_kwargs = params.get('engine_kwargs', {})
            if engine_kwargs and not isinstance(engine_kwargs, Mapping):
                raise TypeError('source.params.engine_kwargs must be a mapping')
            engine = create_sqlalchemy_engine(
                normalize_non_empty_str(url, field='source.uri'),
                module=sqlalchemy_module,
                **dict(engine_kwargs or {}),
            )
            active_executor = create_sqlalchemy_executor(engine, module=sqlalchemy_module)

    if active_executor is None:
        database = params.get('database') or metadata.get('source.path')
        return _read_sqlite_rows(
            str(database) if database else '',
            table=str(table) if table else None,
            sql_path=str(sql_path) if sql_path else None,
            params=sql_params,
            mode=sql_mode,
        )

    if sql_path:
        return _normalize_rows(run_sql_step(active_executor, path=str(sql_path), params=sql_params, mode=sql_mode))

    if hasattr(active_executor, 'fetch_sql') and sql_mode != SQL_MODE_EXECUTE:
        fetch_sql = getattr(active_executor, 'fetch_sql')
        result = fetch_sql('SELECT * FROM "{}"'.format(table), sql_params)
        return _normalize_rows(result)

    if hasattr(active_executor, 'execute_sql'):
        execute_sql = getattr(active_executor, 'execute_sql')
        return execute_sql('SELECT * FROM "{}"'.format(table), sql_params)

    temp_sql = 'SELECT * FROM "{}"'.format(table)
    temp_handle = tempfile.NamedTemporaryFile(delete=False, suffix='.sql')
    temp_path = Path(temp_handle.name)
    try:
        temp_handle.write(temp_sql.encode('utf-8'))
    finally:
        temp_handle.close()
    try:
        return _normalize_rows(run_sql_step(active_executor, path=str(temp_path), params=sql_params, mode=sql_mode))
    finally:
        if temp_path.exists():
            temp_path.unlink()


def read_duckdb_source(
    metadata: Mapping[str, object],
    *,
    module: Optional[object] = None,
) -> object:
    """Read rows from a DuckDB source."""
    params = _resolve_params(metadata, 'source.params')
    sql_path = metadata.get('sql.path')
    table = metadata.get('source.table')
    if not sql_path and not table:
        raise ValueError('source.table or sql.path is required for duckdb source')

    sql_mode = resolve_sql_mode(metadata)
    sql_params = build_sql_params(metadata)
    database = params.get('database') or metadata.get('source.path')
    return _read_duckdb_rows(
        str(database) if database else '',
        table=str(table) if table else None,
        sql_path=str(sql_path) if sql_path else None,
        params=sql_params,
        mode=sql_mode,
        module=module,
    )


def _sqlite_type(value: object) -> str:
    if isinstance(value, bool):
        return 'INTEGER'
    if isinstance(value, int):
        return 'INTEGER'
    if isinstance(value, float):
        return 'REAL'
    return 'TEXT'


def _coerce_row_payload(rows: object) -> Tuple[Sequence[Mapping[str, object]], Optional[int]]:
    if isinstance(rows, (list, tuple)) and (not rows or isinstance(rows[0], Mapping)):
        return rows, len(rows)
    raise TypeError('rdbms sink expects a list of mappings')


def _write_sqlite_rows(
    database: str,
    *,
    table: str,
    rows: Sequence[Mapping[str, object]],
    mode: str,
) -> int:
    if not database:
        raise ValueError('sink.database is required for sqlite fallback')
    if not rows:
        return 0
    columns = list(rows[0].keys())
    column_defs = ', '.join(
        f'"{column}" {_sqlite_type(rows[0][column])}'
        for column in columns
    )
    insert_cols = ', '.join(f'"{column}"' for column in columns)
    placeholders = ', '.join('?' for _ in columns)
    conn = sqlite3.connect(database)
    cursor = None
    try:
        cursor = conn.cursor()
        if mode == 'overwrite':
            cursor.execute(f'DROP TABLE IF EXISTS "{table}"')
        cursor.execute(f'CREATE TABLE IF NOT EXISTS "{table}" ({column_defs})')
        values = [[row.get(column) for column in columns] for row in rows]
        cursor.executemany(
            f'INSERT INTO "{table}" ({insert_cols}) VALUES ({placeholders})',
            values,
        )
        conn.commit()
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()
    return len(rows)


def _write_duckdb_rows(
    database: str,
    *,
    table: str,
    rows: Sequence[Mapping[str, object]],
    mode: str,
    module: Optional[object],
) -> int:
    if not database:
        raise ValueError('sink.database is required for duckdb sink')
    if not rows:
        return 0
    columns = list(rows[0].keys())
    column_defs = ', '.join(
        f'"{column}" {_sqlite_type(rows[0][column])}'
        for column in columns
    )
    insert_cols = ', '.join(f'"{column}"' for column in columns)
    placeholders = ', '.join('?' for _ in columns)
    conn = create_duckdb_connection(database, module=module)
    try:
        if mode == 'overwrite':
            conn.execute(f'DROP TABLE IF EXISTS "{table}"')
        conn.execute(f'CREATE TABLE IF NOT EXISTS "{table}" ({column_defs})')
        values = [[row.get(column) for column in columns] for row in rows]
        executemany = getattr(conn, 'executemany', None)
        if callable(executemany):
            executemany(
                f'INSERT INTO "{table}" ({insert_cols}) VALUES ({placeholders})',
                values,
            )
        else:
            for row in values:
                conn.execute(
                    f'INSERT INTO "{table}" ({insert_cols}) VALUES ({placeholders})',
                    row,
                )
    finally:
        closer = getattr(conn, 'close', None)
        if callable(closer):
            closer()
    return len(rows)


def write_rdbms_sink(
    metadata: Mapping[str, object],
    rows: object,
    *,
    executor: Optional[object] = None,
    sqlalchemy_module: Optional[object] = None,
) -> object:
    """Write rows to an RDBMS sink using SQLAlchemy or sqlite fallback."""
    sink_table = metadata.get('sink.table')
    if sink_table is None:
        raise ValueError('sink.table is required for rdbms sink')
    table = normalize_non_empty_str(str(sink_table), field='sink.table')
    mode = str(metadata.get('sink.mode') or 'append').lower()
    row_list, row_count = _coerce_row_payload(rows)

    active_executor = executor
    if active_executor is None:
        params = _resolve_params(metadata, 'sink.params')
        url = metadata.get('sink.uri') or params.get('url')
        if url:
            engine_kwargs = params.get('engine_kwargs', {})
            if engine_kwargs and not isinstance(engine_kwargs, Mapping):
                raise TypeError('sink.params.engine_kwargs must be a mapping')
            engine = create_sqlalchemy_engine(
                normalize_non_empty_str(url, field='sink.uri'),
                module=sqlalchemy_module,
                **dict(engine_kwargs or {}),
            )
            active_executor = create_sqlalchemy_executor(engine, module=sqlalchemy_module)

    if active_executor is None:
        params = _resolve_params(metadata, 'sink.params')
        database = metadata.get('sink.database') or metadata.get('sink.path') or params.get('database')
        return _write_sqlite_rows(
            str(database) if database else '',
            table=table,
            rows=row_list,
            mode=mode,
        )

    if mode == 'overwrite' and hasattr(active_executor, 'execute_sql'):
        execute_sql = getattr(active_executor, 'execute_sql')
        execute_sql(f'DELETE FROM "{table}"')

    if hasattr(active_executor, 'execute_sql'):
        execute_sql = getattr(active_executor, 'execute_sql')
        columns = list(row_list[0].keys()) if row_list else []
        if not columns:
            return 0
        insert_cols = ', '.join(f'"{column}"' for column in columns)
        placeholders = ', '.join(f':{column}' for column in columns)
        sql = f'INSERT INTO "{table}" ({insert_cols}) VALUES ({placeholders})'
        for row in row_list:
            execute_sql(sql, row)
        return row_count or 0

    raise AttributeError('rdbms executor does not support execute_sql')


def write_duckdb_sink(
    metadata: Mapping[str, object],
    rows: object,
    *,
    module: Optional[object] = None,
) -> object:
    """Write rows to a DuckDB sink."""
    sink_table = metadata.get('sink.table')
    if sink_table is None:
        raise ValueError('sink.table is required for duckdb sink')
    table = normalize_non_empty_str(str(sink_table), field='sink.table')
    mode = str(metadata.get('sink.mode') or 'append').lower()
    row_list, _ = _coerce_row_payload(rows)
    params = _resolve_params(metadata, 'sink.params')
    database = metadata.get('sink.database') or metadata.get('sink.path') or params.get('database')
    return _write_duckdb_rows(
        str(database) if database else '',
        table=table,
        rows=row_list,
        mode=mode,
        module=module,
    )


def _resolve_ftp_client(
    uri: str,
    *,
    params: Mapping[str, object],
    ftp_class: Optional[object],
) -> Tuple[object, str]:
    parsed = urlparse(normalize_non_empty_str(uri, field='ftp uri'))
    if parsed.scheme != 'ftp':
        raise ValueError('ftp uri must start with ftp://')
    host = parsed.hostname or params.get('host')
    if not host:
        raise ValueError('ftp host is required')
    port = parsed.port or params.get('port') or 21
    username = parsed.username or params.get('username') or params.get('user')
    password = parsed.password or params.get('password')
    timeout = params.get('timeout_s')
    passive = params.get('passive')
    ftp_cls = ftp_class
    if ftp_cls is None:
        import ftplib
        ftp_cls = ftplib.FTP
    ftp = ftp_cls() if callable(ftp_cls) else ftp_cls
    connector = getattr(ftp, 'connect', None)
    if callable(connector):
        if timeout is not None:
            connector(host, int(port), timeout=float(timeout))
        else:
            connector(host, int(port))
    login = getattr(ftp, 'login', None)
    if callable(login):
        if username or password:
            login(user=username, passwd=password)
        else:
            login()
    if passive is not None:
        setter = getattr(ftp, 'set_pasv', None)
        if callable(setter):
            setter(bool(passive))
    path = parsed.path.lstrip('/')
    if not path:
        raise ValueError('ftp uri must include a path')
    return ftp, path


def read_ftp_object(
    uri: str,
    *,
    params: Optional[Mapping[str, object]] = None,
    ftp_class: Optional[object] = None,
) -> bytes:
    """Read bytes from an FTP path."""
    active_params = dict(params or {})
    ftp, path = _resolve_ftp_client(uri, params=active_params, ftp_class=ftp_class)
    chunks = []

    def _collector(chunk: bytes) -> None:
        chunks.append(chunk)

    retr = getattr(ftp, 'retrbinary', None)
    if not callable(retr):
        raise AttributeError('ftp retrbinary not found')
    retr('RETR ' + path, _collector)
    quitter = getattr(ftp, 'quit', None)
    if callable(quitter):
        quitter()
    return b''.join(chunks)


def _write_ftp_object(
    uri: str,
    data: object,
    *,
    params: Mapping[str, object],
    ftp_class: Optional[object],
) -> int:
    ftp, path = _resolve_ftp_client(uri, params=params, ftp_class=ftp_class)
    payload = _coerce_bytes(data)
    stor = getattr(ftp, 'storbinary', None)
    if not callable(stor):
        raise AttributeError('ftp storbinary not found')
    stor('STOR ' + path, BytesIO(payload))
    quitter = getattr(ftp, 'quit', None)
    if callable(quitter):
        quitter()
    return len(payload)


def register_object_store_io(
    io_manager: IOManager,
    *,
    s3_client: Optional[object] = None,
    oss_bucket: Optional[object] = None,
    ftp_class: Optional[object] = None,
    boto3_module: Optional[object] = None,
    oss2_module: Optional[object] = None,
) -> None:
    """Register S3/OSS/FTP IO handlers on an IOManager."""
    def _read(meta: Mapping[str, object]) -> bytes:
        source_type = meta.get('source.type')
        uri = meta.get('source.uri') or meta.get('source.path')
        if not uri:
            raise ValueError('source.uri is required for object store sources')
        params = _resolve_params(meta, 'source.params')
        fmt = meta.get('source.format')
        encoding = str(params.get('encoding') or 'utf-8')
        infer_types = bool(params.get('infer_types', False))
        if source_type == 's3':
            payload = read_s3_object(str(uri), client=s3_client, params=params, boto3_module=boto3_module)
        elif source_type == 'oss':
            payload = read_oss_object(str(uri), bucket=oss_bucket, environ=None, oss2_module=oss2_module)
        elif source_type == 'ftp':
            payload = read_ftp_object(str(uri), params=params, ftp_class=ftp_class)
        else:
            raise ValueError('unsupported source.type for object store')

        if not fmt:
            return payload
        normalized_fmt = normalize_non_empty_str(fmt, field='source.format', lower=True)
        if normalized_fmt == 'csv':
            return read_csv_payload(payload, infer_types=infer_types, encoding=encoding, params=params)
        if normalized_fmt == 'json':
            decoded = json.loads(payload.decode(encoding))
            return list(decoded) if isinstance(decoded, list) else decoded
        if normalized_fmt in ('jsonl', 'binlog-jsonl'):
            rows = []
            for line in payload.decode(encoding).splitlines():
                if not line.strip():
                    continue
                rows.append(json.loads(line))
            return rows
        return payload

    def _write(meta: Mapping[str, object], data: object) -> int:
        sink_type = meta.get('sink.type')
        uri = meta.get('sink.uri') or meta.get('sink.path')
        if not uri:
            raise ValueError('sink.uri is required for object store sinks')
        params = _resolve_params(meta, 'sink.params')
        fmt = meta.get('sink.format')
        encoding = str(params.get('encoding') or 'utf-8')
        payload: object = data
        rows_count = _count_rows(data)
        if fmt:
            normalized_fmt = normalize_non_empty_str(fmt, field='sink.format', lower=True)
            if normalized_fmt == 'csv':
                if not (isinstance(data, (list, tuple)) and (not data or isinstance(data[0], Mapping))):
                    raise TypeError('csv sink expects a list of mappings')
                payload = write_csv_payload(data, encoding=encoding, params=params)
            elif normalized_fmt == 'json':
                if isinstance(data, (bytes, bytearray, memoryview, str)):
                    payload = _coerce_bytes(data)
                else:
                    payload = json.dumps(data, indent=2).encode(encoding)
            elif normalized_fmt == 'jsonl':
                if not (isinstance(data, (list, tuple)) and (not data or isinstance(data[0], Mapping))):
                    raise TypeError('jsonl sink expects a list of mappings')
                payload = _encode_jsonl(data, encoding=encoding)
            else:
                payload = _coerce_bytes(data)
        else:
            payload = _coerce_bytes(data)
        if sink_type == 's3':
            written = write_s3_object(str(uri), payload, client=s3_client, params=params, boto3_module=boto3_module)
            return rows_count if rows_count is not None else written
        if sink_type == 'oss':
            written = write_oss_object(str(uri), payload, bucket=oss_bucket, environ=None, oss2_module=oss2_module)
            return rows_count if rows_count is not None else written
        if sink_type == 'ftp':
            written = _write_ftp_object(str(uri), payload, params=params, ftp_class=ftp_class)
            return rows_count if rows_count is not None else written
        raise ValueError('unsupported sink.type for object store')

    io_manager.register_source('s3', _read)
    io_manager.register_source('oss', _read)
    io_manager.register_source('ftp', _read)
    io_manager.register_sink('s3', _write)
    io_manager.register_sink('oss', _write)
    io_manager.register_sink('ftp', _write)


def register_binlog_io(io_manager: IOManager) -> None:
    """Register binlog source handler on an IOManager."""
    def _read(meta: Mapping[str, object]) -> object:
        return read_binlog_source(meta)

    io_manager.register_source('binlog', _read)


def register_rdbms_io(
    io_manager: IOManager,
    *,
    executor: Optional[object] = None,
    sqlalchemy_module: Optional[object] = None,
) -> None:
    """Register RDBMS IO handlers on an IOManager."""
    def _read(meta: Mapping[str, object]) -> object:
        return read_rdbms_source(meta, executor=executor, sqlalchemy_module=sqlalchemy_module)

    def _write(meta: Mapping[str, object], data: object) -> object:
        return write_rdbms_sink(meta, data, executor=executor, sqlalchemy_module=sqlalchemy_module)

    io_manager.register_source('rdbms', _read)
    io_manager.register_sink('rdbms', _write)


def register_duckdb_io(
    io_manager: IOManager,
    *,
    module: Optional[object] = None,
) -> None:
    """Register DuckDB IO handlers on an IOManager."""
    def _read(meta: Mapping[str, object]) -> object:
        return read_duckdb_source(meta, module=module)

    def _write(meta: Mapping[str, object], data: object) -> object:
        return write_duckdb_sink(meta, data, module=module)

    io_manager.register_source('duckdb', _read)
    io_manager.register_sink('duckdb', _write)


def register_file_io(
    io_manager: IOManager,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    arrow_module: Optional[object] = None,
) -> None:
    """Register file IO handlers (csv/parquet/feather/json/jsonl) on an IOManager."""
    def _read(meta: Mapping[str, object]) -> object:
        return read_file_source(
            meta,
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )

    def _write(meta: Mapping[str, object], data: object) -> object:
        return write_file_sink(
            meta,
            data,
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )

    io_manager.register_source('file', _read)
    io_manager.register_sink('file', _write)


def register_dolphindb_io(
    io_manager: IOManager,
    *,
    client: Optional[DolphinDbClient] = None,
    reader: Optional[object] = None,
    writer: Optional[object] = None,
) -> None:
    """Register DolphinDB source/sink handlers on an IOManager."""
    def _read(meta: Mapping[str, object]) -> object:
        if reader is not None and callable(reader):
            return reader(meta)
        return read_dolphindb_source(meta, client=client)

    def _write(meta: Mapping[str, object], data: object) -> object:
        if writer is not None and callable(writer):
            return writer(meta, data)
        script_path = meta.get('ddb.script.path') or meta.get('sink.script.path')
        params = _resolve_params(meta, 'ddb.params') if 'ddb.params' in meta else _resolve_params(meta, 'sink.params')
        params = _merge_ddb_params(meta, params)
        if client is not None:
            if not script_path:
                raise ValueError('dolphindb sink requires ddb.script.path or sink.script.path when client is provided')
            return client.run_script(str(script_path), params)
        sink_path = meta.get('sink.path')
        if sink_path:
            payload = {
                'database': meta.get('sink.database'),
                'table': meta.get('sink.table'),
                'mode': meta.get('sink.mode'),
                'rows': data,
                'metadata': {key: meta.get(key) for key in _DDB_PARAM_KEYS if key in meta},
            }
            Path(str(sink_path)).write_text(json.dumps(payload, indent=2), encoding='utf-8')
            return _count_rows(data) or 0
        raise ValueError('dolphindb sink requires client or sink.path fallback')

    if reader is not None or client is not None:
        io_manager.register_source('dolphindb', _read)
    io_manager.register_sink('dolphindb', _write)


def register_api_io(io_manager: IOManager) -> None:
    """Register HTTP API source handler on an IOManager."""
    def _read(meta: Mapping[str, object]) -> object:
        return read_api_source(meta)

    io_manager.register_source('api', _read)


def register_redis_snapshot_io(
    io_manager: IOManager,
    *,
    client: Optional[Any] = None,
    module: Optional[object] = None,
) -> None:
    """Register Redis snapshot source handler on an IOManager.

    Compatible with Redis-protocol engines (for example, Dragonfly) when used
    with core Redis commands.
    """
    def _read(meta: Mapping[str, object]) -> object:
        params = _resolve_params(meta, 'source.params')
        return read_redis_snapshot(
            client=client,
            url=meta.get('source.uri') or meta.get('source.url') or params.get('url'),
            host=params.get('host'),
            port=params.get('port'),
            db=params.get('db'),
            match=params.get('match'),
            count=int(params.get('count', 1000)),
            decode=bool(params.get('decode', True)),
            include_types=params.get('include_types'),
            module=module,
        )

    io_manager.register_source('redis', _read)
