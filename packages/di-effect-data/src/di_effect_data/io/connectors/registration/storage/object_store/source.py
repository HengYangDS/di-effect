"""Object-store source-handler construction.

Responsibility: Build object-store source handlers for storage connector registration.
Usage: Internal to `di_effect_data.io.connectors.registration.storage.object_store.register`.
Boundary: No public registration API ownership.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Callable
from typing import Mapping
from typing import Optional

from di_effect_adapters.storage.oss import read_oss_object
from di_effect_adapters.storage.s3 import read_s3_object
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.access import resolve_params
from di_effect_data.io.connectors.network.ftp.io import read_ftp_object
from di_effect_data.io.connectors.network.sftp.io import read_sftp_object
from di_effect_data.io.connectors.semantics import CONNECTOR_FTP
from di_effect_data.io.connectors.semantics import CONNECTOR_OSS
from di_effect_data.io.connectors.semantics import CONNECTOR_S3
from di_effect_data.io.connectors.semantics import CONNECTOR_SFTP
from di_effect_data.io.connectors.semantics import SOURCE_FORMAT_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PATH_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TYPE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_URI_KEY
from di_effect_data.io.runtime.handlers import SourceHandler
from di_effect_data.io.tabular.formats.csv.rows import read_csv_payload

# ============================================================================
# Public API
# ============================================================================


def build_object_store_source_handler(
    *,
    s3_client: Optional[object] = None,
    oss_bucket: Optional[object] = None,
    ftp_class: Optional[object] = None,
    sftp_client: Optional[object] = None,
    boto3_module: Optional[object] = None,
    oss2_module: Optional[object] = None,
    paramiko_module: Optional[object] = None,
) -> SourceHandler:
    """Build one object-store source handler."""
    runtime = _ObjectStoreSourceRuntime(
        s3_client=s3_client,
        oss_bucket=oss_bucket,
        ftp_class=ftp_class,
        sftp_client=sftp_client,
        boto3_module=boto3_module,
        oss2_module=oss2_module,
        paramiko_module=paramiko_module,
    )

    def _read(meta: Mapping[str, object]) -> object:
        return _read_object_store_source(
            meta,
            runtime=runtime,
        )

    return _read


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ObjectStoreSourceRuntime:
    """Injected object-store backend handles."""

    s3_client: Optional[object]
    oss_bucket: Optional[object]
    ftp_class: Optional[object]
    sftp_client: Optional[object]
    boto3_module: Optional[object]
    oss2_module: Optional[object]
    paramiko_module: Optional[object]


def _read_object_store_source(
    meta: Mapping[str, object],
    *,
    runtime: _ObjectStoreSourceRuntime,
) -> object:
    """Read one object-store source payload."""
    source_type = meta.get(SOURCE_TYPE_KEY)
    uri = meta.get(SOURCE_URI_KEY) or meta.get(SOURCE_PATH_KEY)
    if not uri:
        message = f'{SOURCE_URI_KEY} is required for object store sources'
        raise ValueError(message)
    params = resolve_params(meta, SOURCE_PARAMS_KEY)
    fmt = meta.get(SOURCE_FORMAT_KEY)
    encoding = str(params.get('encoding') or 'utf-8')
    infer_types = bool(params.get('infer_types', False))
    payload = _read_object_store_payload(
        source_type,
        str(uri),
        params=params,
        runtime=runtime,
    )
    return _decode_object_store_payload(
        payload,
        fmt=fmt,
        encoding=encoding,
        infer_types=infer_types,
        params=params,
    )


def _read_object_store_payload(
    source_type: object,
    uri: str,
    *,
    params: Mapping[str, object],
    runtime: _ObjectStoreSourceRuntime,
) -> bytes:
    """Read raw bytes from one object-store backend."""
    source_key = normalize_non_empty_str(source_type, field=SOURCE_TYPE_KEY, lower=True)
    reader = _OBJECT_STORE_SOURCE_READERS.get(source_key)
    if reader is None:
        message = f'unsupported {SOURCE_TYPE_KEY} for object store'
        raise ValueError(message)
    return reader(uri, params, runtime)


def _decode_object_store_payload(
    payload: bytes,
    *,
    fmt: object,
    encoding: str,
    infer_types: bool,
    params: Mapping[str, object],
) -> object:
    """Decode raw object-store bytes according to source format."""
    if not fmt:
        return payload
    normalized_fmt = normalize_non_empty_str(fmt, field=SOURCE_FORMAT_KEY, lower=True)
    if normalized_fmt == 'csv':
        return read_csv_payload(
            payload,
            infer_types=infer_types,
            encoding=encoding,
            params=params,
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


def _read_s3_payload(
    uri: str,
    params: Mapping[str, object],
    runtime: _ObjectStoreSourceRuntime,
) -> bytes:
    """Read one S3 payload."""
    return read_s3_object(
        uri,
        client=runtime.s3_client,
        params=params,
        boto3_module=runtime.boto3_module,
    )


def _read_oss_payload(
    uri: str,
    _params: Mapping[str, object],
    runtime: _ObjectStoreSourceRuntime,
) -> bytes:
    """Read one OSS payload."""
    return read_oss_object(
        uri,
        bucket=runtime.oss_bucket,
        environ=None,
        oss2_module=runtime.oss2_module,
    )


def _read_ftp_payload(
    uri: str,
    params: Mapping[str, object],
    runtime: _ObjectStoreSourceRuntime,
) -> bytes:
    """Read one FTP payload."""
    return read_ftp_object(uri, params=params, ftp_class=runtime.ftp_class)


def _read_sftp_payload(
    uri: str,
    params: Mapping[str, object],
    runtime: _ObjectStoreSourceRuntime,
) -> bytes:
    """Read one SFTP payload."""
    return read_sftp_object(
        uri,
        params=params,
        client=runtime.sftp_client,
        paramiko_module=runtime.paramiko_module,
    )


# ============================================================================
# Module State
# ============================================================================

_ObjectStoreSourceReader = Callable[
    [str, Mapping[str, object], _ObjectStoreSourceRuntime],
    bytes,
]
_OBJECT_STORE_SOURCE_READERS: Mapping[str, _ObjectStoreSourceReader] = {
    CONNECTOR_S3: _read_s3_payload,
    CONNECTOR_OSS: _read_oss_payload,
    CONNECTOR_FTP: _read_ftp_payload,
    CONNECTOR_SFTP: _read_sftp_payload,
}
