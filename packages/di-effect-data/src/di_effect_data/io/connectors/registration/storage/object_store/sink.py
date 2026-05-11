"""Object-store sink-handler construction.

Responsibility: Build object-store sink handlers for storage connector registration.
Usage: Internal to `di_effect_data.io.connectors.registration.storage.object_store.register`.
Boundary: No public registration API ownership.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Mapping
from typing import Optional

from di_effect_adapters.storage.object_store import coerce_object_payload_bytes
from di_effect_adapters.storage.oss import write_oss_object
from di_effect_adapters.storage.s3 import write_s3_object
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.access import resolve_params
from di_effect_data.io.connectors.network.ftp.io import write_ftp_object
from di_effect_data.io.connectors.network.sftp.io import write_sftp_object
from di_effect_data.io.connectors.semantics import CONNECTOR_FTP
from di_effect_data.io.connectors.semantics import CONNECTOR_OSS
from di_effect_data.io.connectors.semantics import CONNECTOR_S3
from di_effect_data.io.connectors.semantics import CONNECTOR_SFTP
from di_effect_data.io.connectors.semantics import SINK_FORMAT_KEY
from di_effect_data.io.connectors.semantics import SINK_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SINK_PATH_KEY
from di_effect_data.io.connectors.semantics import SINK_TYPE_KEY
from di_effect_data.io.connectors.semantics import SINK_URI_KEY
from di_effect_data.io.connectors.tabular.jsonl import encode_jsonl
from di_effect_data.io.connectors.tabular.rows import count_rows
from di_effect_data.io.connectors.tabular.rows import mapping_rows
from di_effect_data.io.runtime.handlers import SinkHandler
from di_effect_data.io.tabular.formats.csv.rows import write_csv_payload
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document

# ============================================================================
# Public API
# ============================================================================


def build_object_store_sink_handler(
    *,
    s3_client: Optional[object] = None,
    oss_bucket: Optional[object] = None,
    ftp_class: Optional[object] = None,
    sftp_client: Optional[object] = None,
    boto3_module: Optional[object] = None,
    oss2_module: Optional[object] = None,
    paramiko_module: Optional[object] = None,
) -> SinkHandler:
    """Build one object-store sink handler."""
    runtime = _ObjectStoreSinkRuntime(
        s3_client=s3_client,
        oss_bucket=oss_bucket,
        ftp_class=ftp_class,
        sftp_client=sftp_client,
        boto3_module=boto3_module,
        oss2_module=oss2_module,
        paramiko_module=paramiko_module,
    )

    def _write(meta: Mapping[str, object], data: object) -> object:
        return _write_object_store_sink(
            meta,
            data,
            runtime=runtime,
        )

    return _write


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ObjectStoreSinkRuntime:
    """Injected object-store backend handles."""

    s3_client: Optional[object]
    oss_bucket: Optional[object]
    ftp_class: Optional[object]
    sftp_client: Optional[object]
    boto3_module: Optional[object]
    oss2_module: Optional[object]
    paramiko_module: Optional[object]


def _write_object_store_sink(
    meta: Mapping[str, object],
    data: object,
    *,
    runtime: _ObjectStoreSinkRuntime,
) -> int:
    """Write one object-store sink payload."""
    sink_type = meta.get(SINK_TYPE_KEY)
    uri = meta.get(SINK_URI_KEY) or meta.get(SINK_PATH_KEY)
    if not uri:
        message = f'{SINK_URI_KEY} is required for object store sinks'
        raise ValueError(message)
    params = resolve_params(meta, SINK_PARAMS_KEY)
    encoding = str(params.get('encoding') or 'utf-8')
    payload = _encode_object_store_payload(
        data,
        fmt=meta.get(SINK_FORMAT_KEY),
        encoding=encoding,
        params=params,
    )
    rows_count = count_rows(data)
    return _write_object_store_payload(
        sink_type,
        str(uri),
        payload,
        rows_count=rows_count,
        params=params,
        runtime=runtime,
    )


def _encode_object_store_payload(
    data: object,
    *,
    fmt: object,
    encoding: str,
    params: Mapping[str, object],
) -> object:
    """Encode one object-store sink payload according to sink format."""
    if not fmt:
        return coerce_object_payload_bytes(data)
    normalized_fmt = normalize_non_empty_str(fmt, field=SINK_FORMAT_KEY, lower=True)
    if normalized_fmt == 'csv':
        row_list = mapping_rows(data)
        if row_list is None:
            raise TypeError('csv sink expects a list of mappings')
        return write_csv_payload(row_list, encoding=encoding, params=params)
    if normalized_fmt == 'json':
        if isinstance(data, (bytes, bytearray, memoryview, str)):
            return coerce_object_payload_bytes(data)
        return dump_json_document(data, indent=2).encode(encoding)
    if normalized_fmt == 'jsonl':
        row_list = mapping_rows(data)
        if row_list is None:
            raise TypeError('jsonl sink expects a list of mappings')
        return encode_jsonl(row_list, encoding=encoding)
    return coerce_object_payload_bytes(data)


def _write_object_store_payload(
    sink_type: object,
    uri: str,
    payload: object,
    *,
    rows_count: Optional[int],
    params: Mapping[str, object],
    runtime: _ObjectStoreSinkRuntime,
) -> int:
    """Write encoded payload to one object-store backend."""
    sink_key = normalize_non_empty_str(sink_type, field=SINK_TYPE_KEY, lower=True)
    writer = _OBJECT_STORE_SINK_WRITERS.get(sink_key)
    if writer is not None:
        written = writer(uri, payload, params, runtime)
        return rows_count if rows_count is not None else written
    message = f'unsupported {SINK_TYPE_KEY} for object store'
    raise ValueError(message)


def _write_s3_payload(
    uri: str,
    payload: object,
    params: Mapping[str, object],
    runtime: _ObjectStoreSinkRuntime,
) -> int:
    """Write one S3 payload."""
    return write_s3_object(
        uri,
        payload,
        client=runtime.s3_client,
        params=params,
        boto3_module=runtime.boto3_module,
    )


def _write_oss_payload(
    uri: str,
    payload: object,
    _params: Mapping[str, object],
    runtime: _ObjectStoreSinkRuntime,
) -> int:
    """Write one OSS payload."""
    return write_oss_object(
        uri,
        payload,
        bucket=runtime.oss_bucket,
        environ=None,
        oss2_module=runtime.oss2_module,
    )


def _write_ftp_payload(
    uri: str,
    payload: object,
    params: Mapping[str, object],
    runtime: _ObjectStoreSinkRuntime,
) -> int:
    """Write one FTP payload."""
    return write_ftp_object(uri, payload, params=params, ftp_class=runtime.ftp_class)


def _write_sftp_payload(
    uri: str,
    payload: object,
    params: Mapping[str, object],
    runtime: _ObjectStoreSinkRuntime,
) -> int:
    """Write one SFTP payload."""
    return write_sftp_object(
        uri,
        payload,
        params=params,
        client=runtime.sftp_client,
        paramiko_module=runtime.paramiko_module,
    )


# ============================================================================
# Module State
# ============================================================================

_ObjectStoreSinkWriter = Callable[
    [str, object, Mapping[str, object], _ObjectStoreSinkRuntime],
    int,
]
_OBJECT_STORE_SINK_WRITERS: Mapping[str, _ObjectStoreSinkWriter] = {
    CONNECTOR_S3: _write_s3_payload,
    CONNECTOR_OSS: _write_oss_payload,
    CONNECTOR_FTP: _write_ftp_payload,
    CONNECTOR_SFTP: _write_sftp_payload,
}
