"""IOManager registration helpers for data platform connectors.

Responsibility: Provide IOManager registration helpers so connector wiring stays centralized.
Usage: Call register_*_io during IOManager setup to enable connector types.
Boundary: Does not implement connector IO; delegates to connector implementations at runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Any
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_adapters.object_store import coerce_object_payload_bytes
from di_effect_adapters.cloud.oss import read_oss_object
from di_effect_adapters.cloud.oss import write_oss_object
from di_effect_adapters.cloud.s3 import read_s3_object
from di_effect_adapters.cloud.s3 import write_s3_object
from di_effect_core.normalize.numbers import normalize_int
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io_runtime import IOManager
from di_effect_data.io_runtime import SinkHandler
from di_effect_data.io_runtime import SourceHandler
from di_effect_data.metadata_keys import DDB_PARAMS
from di_effect_data.metadata_keys import RESOURCE_TYPE
from di_effect_data.metadata_keys import RESOURCE_URI
from di_effect_data.dataeng.csv_io import read_csv_payload
from di_effect_data.dataeng.csv_io import write_csv_payload
from di_effect_adapters.db.dolphindb.client import DolphinDbClient
from di_effect_adapters.db.redis import read_redis_snapshot
from di_effect_stdlib.config.loaders.files import write_json_mapping

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'register_api_io',
    'register_binlog_io',
    'register_dolphindb_io',
    'register_duckdb_io',
    'register_file_io',
    'register_object_store_io',
    'register_rdbms_io',
    'register_redis_snapshot_io',
]

# ============================================================================
# Public API
# ============================================================================


def register_object_store_io(  # noqa: C901, PLR0915
    io_manager: IOManager,
    *,
    s3_client: Optional[object] = None,
    oss_bucket: Optional[object] = None,
    ftp_class: Optional[object] = None,
    boto3_module: Optional[object] = None,
    oss2_module: Optional[object] = None,
) -> None:
    """Register object store IO handlers on an IOManager.

    Args:
        io_manager (IOManager): IOManager to register handlers on.
        s3_client (Optional[object]): Optional boto3 client instance.
        oss_bucket (Optional[object]): Optional OSS bucket handle.
        ftp_class (Optional[object]): Optional FTP client class override.
        boto3_module (Optional[object]): Optional boto3 module override.
        oss2_module (Optional[object]): Optional oss2 module override.
    """
    from di_effect_data.dataeng.io_connectors.base import _count_rows
    from di_effect_data.dataeng.io_connectors.base import _encode_jsonl
    from di_effect_data.dataeng.io_connectors.base import _resolve_params
    from di_effect_data.dataeng.io_connectors.ftp import _write_ftp_object
    from di_effect_data.dataeng.io_connectors.ftp import read_ftp_object

    def _read(meta: Mapping[str, object]) -> object:  # noqa: C901
        source_type = meta.get('source.type')
        uri = meta.get('source.uri') or meta.get('source.path')
        if not uri:
            raise ValueError('source.uri is required for object store sources')
        params = _resolve_params(meta, 'source.params')
        fmt = meta.get('source.format')
        encoding = str(params.get('encoding') or 'utf-8')
        infer_types = bool(params.get('infer_types', False))
        if source_type == 's3':
            payload = read_s3_object(
                str(uri), client=s3_client, params=params, boto3_module=boto3_module
            )
        elif source_type == 'oss':
            payload = read_oss_object(
                str(uri), bucket=oss_bucket, environ=None, oss2_module=oss2_module
            )
        elif source_type == 'ftp':
            payload = read_ftp_object(str(uri), params=params, ftp_class=ftp_class)
        else:
            raise ValueError('unsupported source.type for object store')

        if not fmt:
            return payload
        normalized_fmt = normalize_non_empty_str(fmt, field='source.format', lower=True)
        if normalized_fmt == 'csv':
            return read_csv_payload(
                payload, infer_types=infer_types, encoding=encoding, params=params
            )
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

    def _write(meta: Mapping[str, object], data: object) -> int:  # noqa: C901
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
                if not (
                    isinstance(data, (list, tuple)) and (not data or isinstance(data[0], Mapping))
                ):
                    raise TypeError('csv sink expects a list of mappings')
                payload = write_csv_payload(data, encoding=encoding, params=params)
            elif normalized_fmt == 'json':
                if isinstance(data, (bytes, bytearray, memoryview, str)):
                    payload = coerce_object_payload_bytes(data)
                else:
                    payload = json.dumps(data, indent=2).encode(encoding)
            elif normalized_fmt == 'jsonl':
                if not (
                    isinstance(data, (list, tuple)) and (not data or isinstance(data[0], Mapping))
                ):
                    raise TypeError('jsonl sink expects a list of mappings')
                payload = _encode_jsonl(data, encoding=encoding)
            else:
                payload = coerce_object_payload_bytes(data)
        else:
            payload = coerce_object_payload_bytes(data)
        if sink_type == 's3':
            written = write_s3_object(
                str(uri), payload, client=s3_client, params=params, boto3_module=boto3_module
            )
            return rows_count if rows_count is not None else written
        if sink_type == 'oss':
            written = write_oss_object(
                str(uri), payload, bucket=oss_bucket, environ=None, oss2_module=oss2_module
            )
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
    """Register binlog source handler on an IOManager.

    Args:
        io_manager (IOManager): IOManager to register handlers on.
    """
    from di_effect_data.dataeng.io_connectors.binlog import read_binlog_source

    def _read(meta: Mapping[str, object]) -> object:
        return read_binlog_source(meta)

    io_manager.register_source('binlog', _read)


def register_rdbms_io(
    io_manager: IOManager,
    *,
    executor: Optional[object] = None,
    sqlalchemy_module: Optional[object] = None,
) -> None:
    """Register RDBMS IO handlers on an IOManager.

    Args:
        io_manager (IOManager): IOManager to register handlers on.
        executor (Optional[object]): Optional executor override for SQL execution.
        sqlalchemy_module (Optional[object]): Optional SQLAlchemy module override.
    """
    from di_effect_data.dataeng.io_connectors.rdbms import read_rdbms_source
    from di_effect_data.dataeng.io_connectors.rdbms import write_rdbms_sink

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
    """Register DuckDB IO handlers on an IOManager.

    Args:
        io_manager (IOManager): IOManager to register handlers on.
        module (Optional[object]): Optional duckdb module override.
    """
    from di_effect_data.dataeng.io_connectors.duckdb import read_duckdb_source
    from di_effect_data.dataeng.io_connectors.duckdb import write_duckdb_sink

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
    """Register file IO handlers on an IOManager.

    Args:
        io_manager (IOManager): IOManager to register handlers on.
        pandas_module (Optional[object]): Optional pandas module override.
        polars_module (Optional[object]): Optional polars module override.
        arrow_module (Optional[object]): Optional pyarrow module override.
    """
    from di_effect_data.dataeng.io_connectors.files import read_file_source
    from di_effect_data.dataeng.io_connectors.files import write_file_sink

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
    reader: Optional[SourceHandler] = None,
    writer: Optional[SinkHandler] = None,
) -> None:
    """Register DolphinDB source/sink handlers on an IOManager.

    Args:
        io_manager (IOManager): IOManager to register handlers on.
        client (Optional[DolphinDbClient]): Optional DolphinDb client override.
        reader (Optional[SourceHandler]): Optional read handler override.
        writer (Optional[SinkHandler]): Optional write handler override.
    """
    from di_effect_data.dataeng.io_connectors.base import _DDB_PARAM_KEYS
    from di_effect_data.dataeng.io_connectors.base import _count_rows
    from di_effect_data.dataeng.io_connectors.base import _merge_ddb_params
    from di_effect_data.dataeng.io_connectors.base import _resolve_params
    from di_effect_data.dataeng.io_connectors.dolphindb import read_dolphindb_source

    def _read(meta: Mapping[str, object]) -> object:
        if reader is not None:
            return reader(meta)
        return read_dolphindb_source(meta, client=client)

    def _write(meta: Mapping[str, object], data: object) -> object:
        if writer is not None:
            return writer(meta, data)
        script_path = meta.get(RESOURCE_URI)
        params = (
            _resolve_params(meta, DDB_PARAMS)
            if DDB_PARAMS in meta
            else _resolve_params(meta, 'sink.params')
        )
        params = _merge_ddb_params(meta, params)
        if client is not None:
            if not script_path:
                message = 'dolphindb sink requires {0} when client is provided'.format(RESOURCE_URI)
                raise ValueError(message)
            resource_type = meta.get(RESOURCE_TYPE)
            if resource_type is not None and str(resource_type) != 'ddb':
                raise ValueError('resource.type must be ddb for dolphindb sink')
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
            write_json_mapping(Path(str(sink_path)), payload, ensure_parent=True)
            return _count_rows(data) or 0
        raise ValueError('dolphindb sink requires client or sink.path fallback')

    if reader is not None or client is not None:
        io_manager.register_source('dolphindb', _read)
    io_manager.register_sink('dolphindb', _write)


def register_api_io(io_manager: IOManager) -> None:
    """Register HTTP API source handler on an IOManager.

    Args:
        io_manager (IOManager): IOManager to register handlers on.
    """
    from di_effect_data.dataeng.io_connectors.api import read_api_source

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

    Args:
        io_manager (IOManager): IOManager to register handlers on.
        client (Optional[Any]): Optional Redis client override.
        module (Optional[object]): Optional redis module override.
    """
    from di_effect_data.dataeng.io_connectors.base import _resolve_params

    def _read(meta: Mapping[str, object]) -> object:
        params = _resolve_params(meta, 'source.params')
        url_value = _coerce_optional_str(
            meta.get('source.uri') or meta.get('source.url') or params.get('url')
        )
        host_value = _coerce_optional_str(params.get('host'))
        match_value = _coerce_optional_str(params.get('match'))
        include_types = _coerce_str_sequence(params.get('include_types'))
        return read_redis_snapshot(
            client=client,
            url=url_value,
            host=host_value,
            port=_coerce_optional_int(params.get('port')),
            db=_coerce_optional_int(params.get('db')),
            match=match_value,
            count=normalize_int(params.get('count'), default=1000),
            decode=bool(params.get('decode', True)),
            include_types=include_types,
            module=module,
        )

    io_manager.register_source('redis', _read)


# ============================================================================
# Private Helpers
# ============================================================================


def _coerce_optional_int(value: object) -> Optional[int]:
    """Coerce optional int.

    Args:
        value (object): Input value.

    Returns:
        Optional[int]: Computed result.
    """
    if value is None:
        return None
    return normalize_int(value, default=0)


def _coerce_optional_str(value: object) -> Optional[str]:
    """Coerce optional str.

    Args:
        value (object): Input value.

    Returns:
        Optional[str]: Computed result.
    """
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return str(value)


def _coerce_str_sequence(value: object) -> Optional[Sequence[str]]:
    """Coerce str sequence.

    Args:
        value (object): Input value.

    Returns:
        Optional[Sequence[str]]: Computed result.
    """
    if value is None:
        return None
    if isinstance(value, str):
        return (value,)
    if isinstance(value, (list, tuple)):
        return tuple(str(item) for item in value)
    return None
