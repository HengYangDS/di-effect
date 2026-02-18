"""IO metadata helpers for low-code pipeline specs.

Responsibility: Define IO metadata helpers for low-code pipeline specs.
Usage: Use when defining or composing pipeline specs or plans.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'api_source',
    'dolphindb_source',
    'dolphindb_sink',
    'duckdb_source',
    'duckdb_sink',
    'file_sink',
    'file_source',
    'ftp_sink',
    'ftp_source',
    'http_source',
    'oss_sink',
    'oss_source',
    'rdbms_sink',
    'rdbms_source',
    'redis_source',
    's3_sink',
    's3_source',
]

# ============================================================================
# Public API
# ============================================================================


def file_source(
    path: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    return _file_spec('source', path=path, fmt=fmt, params=params)


def file_sink(
    path: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    return _file_spec('sink', path=path, fmt=fmt, params=params)


def api_source(
    url: str,
    *,
    fmt: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    payload: Dict[str, object] = {
        'type': 'api',
        'url': normalize_non_empty_str(url, field='source.url'),
    }
    if fmt is not None:
        payload['format'] = normalize_non_empty_str(fmt, field='source.format', lower=True)
    merged = _merge_params(params)
    if merged:
        payload['params'] = merged
    return payload


def http_source(
    url: str,
    *,
    fmt: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    return api_source(url, fmt=fmt, params=params)


def rdbms_source(
    *,
    table: Optional[str] = None,
    database: Optional[str] = None,
    uri: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    payload: Dict[str, object] = {'type': 'rdbms'}
    if table is not None:
        payload['table'] = normalize_non_empty_str(table, field='source.table')
    if uri is not None:
        payload['uri'] = normalize_non_empty_str(uri, field='source.uri')
    merged = _merge_params(params, database=database)
    if merged:
        payload['params'] = merged
    return payload


def duckdb_source(
    *,
    table: Optional[str] = None,
    database: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    payload: Dict[str, object] = {'type': 'duckdb'}
    if table is not None:
        payload['table'] = normalize_non_empty_str(table, field='source.table')
    merged = _merge_params(params, database=database)
    if merged:
        payload['params'] = merged
    return payload


def rdbms_sink(
    *,
    table: str,
    database: Optional[str] = None,
    uri: Optional[str] = None,
    mode: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    payload: Dict[str, object] = {
        'type': 'rdbms',
        'table': normalize_non_empty_str(table, field='sink.table'),
    }
    if uri is not None:
        payload['uri'] = normalize_non_empty_str(uri, field='sink.uri')
    if mode is not None:
        payload['mode'] = normalize_non_empty_str(mode, field='sink.mode')
    merged = _merge_params(params, database=database)
    if merged:
        payload['params'] = merged
    return payload


def duckdb_sink(
    *,
    table: str,
    database: Optional[str] = None,
    mode: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    payload: Dict[str, object] = {
        'type': 'duckdb',
        'table': normalize_non_empty_str(table, field='sink.table'),
    }
    if database is not None:
        payload['database'] = normalize_non_empty_str(database, field='sink.database')
    if mode is not None:
        payload['mode'] = normalize_non_empty_str(mode, field='sink.mode')
    merged = _merge_params(params)
    if merged:
        payload['params'] = merged
    return payload


def dolphindb_sink(  # noqa: PLR0913
    *,
    database: str,
    table: str,
    path: Optional[str] = None,
    mode: Optional[str] = None,
    table_type: Optional[str] = None,
    table_partition: Optional[Mapping[str, object]] = None,
    table_options: Optional[Mapping[str, object]] = None,
    plugin_name: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    payload: Dict[str, object] = {
        'type': 'dolphindb',
        'database': normalize_non_empty_str(database, field='sink.database'),
        'table': normalize_non_empty_str(table, field='sink.table'),
    }
    if path is not None:
        payload['path'] = normalize_non_empty_str(path, field='sink.path')
    if mode is not None:
        payload['mode'] = normalize_non_empty_str(mode, field='sink.mode')
    if table_type is not None:
        payload['ddb.table.type'] = normalize_non_empty_str(
            table_type,
            field='ddb.table.type',
            lower=True,
        )
    if table_partition is not None:
        payload['ddb.table.partition'] = dict(table_partition)
    if table_options is not None:
        payload['ddb.table.options'] = dict(table_options)
    if plugin_name is not None:
        payload['ddb.plugin.name'] = normalize_non_empty_str(plugin_name, field='ddb.plugin.name')
    merged = _merge_params(params)
    if merged:
        payload['params'] = merged
    return payload


def dolphindb_source(
    *,
    script_path: str,
    target_table: str,
    database: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
    ddb_params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    payload: Dict[str, object] = {
        'type': 'dolphindb',
        'ddb.script.path': normalize_non_empty_str(script_path, field='ddb.script.path'),
    }
    payload['ddb.target.table'] = normalize_non_empty_str(target_table, field='ddb.target.table')
    if database is not None:
        payload['ddb.database'] = normalize_non_empty_str(database, field='ddb.database')
    merged = _merge_params(params)
    if merged:
        payload['params'] = merged
    if ddb_params:
        payload['ddb.params'] = dict(ddb_params)
    return payload


def redis_source(
    uri: str,
    *,
    match: Optional[str] = None,
    decode: Optional[bool] = None,
    count: Optional[int] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    payload: Dict[str, object] = {
        'type': 'redis',
        'uri': normalize_non_empty_str(uri, field='source.uri'),
    }
    merged = _merge_params(
        params,
        match=match,
        decode=decode,
        count=count,
    )
    if merged:
        payload['params'] = merged
    return payload


def s3_source(
    uri: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    return _object_spec('s3', 'source', uri=uri, fmt=fmt, params=params)


def s3_sink(
    uri: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    return _object_spec('s3', 'sink', uri=uri, fmt=fmt, params=params)


def oss_source(
    uri: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    return _object_spec('oss', 'source', uri=uri, fmt=fmt, params=params)


def oss_sink(
    uri: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    return _object_spec('oss', 'sink', uri=uri, fmt=fmt, params=params)


def ftp_source(
    uri: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    return _object_spec('ftp', 'source', uri=uri, fmt=fmt, params=params)


def ftp_sink(
    uri: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    return _object_spec('ftp', 'sink', uri=uri, fmt=fmt, params=params)


# ============================================================================
# Private Helpers
# ============================================================================


def _merge_params(
    params: Optional[Mapping[str, object]],
    **extras: Optional[object],
) -> Optional[Dict[str, object]]:
    merged: Dict[str, object] = dict(params or {})
    for key, value in extras.items():
        if value is not None:
            merged[key] = value
    return merged or None


def _file_spec(
    prefix: str,
    *,
    path: str,
    fmt: str,
    params: Optional[Mapping[str, object]],
) -> Dict[str, object]:
    payload: Dict[str, object] = {
        'type': 'file',
        'path': normalize_non_empty_str(path, field=f'{prefix}.path'),
        'format': normalize_non_empty_str(fmt, field=f'{prefix}.format', lower=True),
    }
    merged = _merge_params(params)
    if merged:
        payload['params'] = merged
    return payload


def _object_spec(
    store: str,
    prefix: str,
    *,
    uri: str,
    fmt: str,
    params: Optional[Mapping[str, object]],
) -> Dict[str, object]:
    payload: Dict[str, object] = {
        'type': normalize_non_empty_str(store, field=f'{prefix}.type', lower=True),
        'uri': normalize_non_empty_str(uri, field=f'{prefix}.uri'),
        'format': normalize_non_empty_str(fmt, field=f'{prefix}.format', lower=True),
    }
    merged = _merge_params(params)
    if merged:
        payload['params'] = merged
    return payload
