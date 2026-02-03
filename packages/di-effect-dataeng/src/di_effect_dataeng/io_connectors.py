"""IO connector helpers for data platform pipelines."""

from io import BytesIO
import tempfile
from pathlib import Path
from typing import Any
from typing import Mapping
from typing import MutableMapping
from typing import Optional
from typing import Tuple
from urllib.parse import urlparse

import sqlite3

from di_effect_core.normalize import normalize_non_empty_str
from di_effect_data.io_runtime import IOManager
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

__all__ = [
    'register_object_store_io',
    'register_rdbms_io',
    'register_redis_snapshot_io',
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
    with sqlite3.connect(database) as conn:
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
        if source_type == 's3':
            return read_s3_object(str(uri), client=s3_client, params=params, boto3_module=boto3_module)
        if source_type == 'oss':
            return read_oss_object(str(uri), bucket=oss_bucket, environ=None, oss2_module=oss2_module)
        if source_type == 'ftp':
            return read_ftp_object(str(uri), params=params, ftp_class=ftp_class)
        raise ValueError('unsupported source.type for object store')

    def _write(meta: Mapping[str, object], data: object) -> int:
        sink_type = meta.get('sink.type')
        uri = meta.get('sink.uri') or meta.get('sink.path')
        if not uri:
            raise ValueError('sink.uri is required for object store sinks')
        params = _resolve_params(meta, 'sink.params')
        if sink_type == 's3':
            return write_s3_object(str(uri), data, client=s3_client, params=params, boto3_module=boto3_module)
        if sink_type == 'oss':
            return write_oss_object(str(uri), data, bucket=oss_bucket, environ=None, oss2_module=oss2_module)
        if sink_type == 'ftp':
            return _write_ftp_object(str(uri), data, params=params, ftp_class=ftp_class)
        raise ValueError('unsupported sink.type for object store')

    io_manager.register_source('s3', _read)
    io_manager.register_source('oss', _read)
    io_manager.register_source('ftp', _read)
    io_manager.register_sink('s3', _write)
    io_manager.register_sink('oss', _write)
    io_manager.register_sink('ftp', _write)


def register_rdbms_io(
    io_manager: IOManager,
    *,
    executor: Optional[object] = None,
    sqlalchemy_module: Optional[object] = None,
) -> None:
    """Register RDBMS IO handlers on an IOManager."""
    def _read(meta: Mapping[str, object]) -> object:
        return read_rdbms_source(meta, executor=executor, sqlalchemy_module=sqlalchemy_module)

    io_manager.register_source('rdbms', _read)


def register_redis_snapshot_io(
    io_manager: IOManager,
    *,
    client: Optional[Any] = None,
    module: Optional[object] = None,
) -> None:
    """Register Redis snapshot source handler on an IOManager."""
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
