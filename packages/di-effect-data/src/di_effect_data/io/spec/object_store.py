"""Object-store IO spec helpers.

Responsibility: Build object store source/sink specs for pipeline metadata.
Usage: Use when describing S3/OSS/FTP/SFTP IO in pipeline specs.
Boundary: No runtime IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.semantics import CONNECTOR_FTP
from di_effect_data.io.connectors.semantics import CONNECTOR_OSS
from di_effect_data.io.connectors.semantics import CONNECTOR_S3
from di_effect_data.io.connectors.semantics import CONNECTOR_SFTP
from di_effect_data.io.connectors.semantics import DIRECTION_SINK
from di_effect_data.io.connectors.semantics import DIRECTION_SOURCE
from di_effect_data.io.connectors.semantics import connector_field_key
from di_effect_data.io.connectors.semantics import connector_type_key
from di_effect_data.io.spec.parameters import merge_params

# ============================================================================
# Public API
# ============================================================================


def s3_source(
    uri: str,
    *,
    fmt: str,
    params: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build an S3 source spec."""
    return _build_object_spec(CONNECTOR_S3, DIRECTION_SOURCE, uri=uri, fmt=fmt, params=params)


def s3_sink(
    uri: str,
    *,
    fmt: str,
    params: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build an S3 sink spec."""
    return _build_object_spec(CONNECTOR_S3, DIRECTION_SINK, uri=uri, fmt=fmt, params=params)


def oss_source(
    uri: str,
    *,
    fmt: str,
    params: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build an OSS source spec."""
    return _build_object_spec(CONNECTOR_OSS, DIRECTION_SOURCE, uri=uri, fmt=fmt, params=params)


def oss_sink(
    uri: str,
    *,
    fmt: str,
    params: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build an OSS sink spec."""
    return _build_object_spec(CONNECTOR_OSS, DIRECTION_SINK, uri=uri, fmt=fmt, params=params)


def ftp_source(
    uri: str,
    *,
    fmt: str,
    params: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build an FTP source spec."""
    return _build_object_spec(CONNECTOR_FTP, DIRECTION_SOURCE, uri=uri, fmt=fmt, params=params)


def ftp_sink(
    uri: str,
    *,
    fmt: str,
    params: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build an FTP sink spec."""
    return _build_object_spec(CONNECTOR_FTP, DIRECTION_SINK, uri=uri, fmt=fmt, params=params)


def sftp_source(
    uri: str,
    *,
    fmt: str,
    params: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build an SFTP source spec."""
    return _build_object_spec(CONNECTOR_SFTP, DIRECTION_SOURCE, uri=uri, fmt=fmt, params=params)


def sftp_sink(
    uri: str,
    *,
    fmt: str,
    params: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build an SFTP sink spec."""
    return _build_object_spec(CONNECTOR_SFTP, DIRECTION_SINK, uri=uri, fmt=fmt, params=params)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_object_spec(
    store: str,
    direction: str,
    *,
    uri: str,
    fmt: str,
    params: Mapping[str, object] | None,
) -> dict[str, object]:
    """Build an object-store IO spec payload."""
    type_key = connector_type_key(direction)
    uri_key = connector_field_key(direction, "uri")
    format_key = connector_field_key(direction, "format")
    params_key = connector_field_key(direction, "params")
    payload: dict[str, object] = {
        type_key: normalize_non_empty_str(store, field=type_key, lower=True),
        uri_key: normalize_non_empty_str(uri, field=uri_key),
        format_key: normalize_non_empty_str(fmt, field=format_key, lower=True),
    }
    merged = merge_params(params)
    if merged:
        payload[params_key] = merged
    return payload
