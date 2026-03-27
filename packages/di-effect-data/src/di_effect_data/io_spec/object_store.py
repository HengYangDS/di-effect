"""Object store IO spec helpers.

Responsibility: Build object store source/sink specs for pipeline metadata.
Usage: Use when describing S3/OSS/FTP IO in pipeline specs.
Boundary: No runtime IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_data.io_spec._shared import _object_spec

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    's3_source',
    's3_sink',
    'oss_source',
    'oss_sink',
    'ftp_source',
    'ftp_sink',
]

# ============================================================================
# Public API
# ============================================================================


def s3_source(
    uri: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build an S3 source spec.

    Args:
        uri (str): Object store URI.
        fmt (str): Data format identifier.
        params (Optional[Mapping[str, object]]): Optional format-specific parameters.

    Returns:
        Dict[str, object]: Spec mapping for S3 source IO.
    """
    return _object_spec('s3', 'source', uri=uri, fmt=fmt, params=params)


def s3_sink(
    uri: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build an S3 sink spec.

    Args:
        uri (str): Object store URI.
        fmt (str): Data format identifier.
        params (Optional[Mapping[str, object]]): Optional format-specific parameters.

    Returns:
        Dict[str, object]: Spec mapping for S3 sink IO.
    """
    return _object_spec('s3', 'sink', uri=uri, fmt=fmt, params=params)


def oss_source(
    uri: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build an OSS source spec.

    Args:
        uri (str): Object store URI.
        fmt (str): Data format identifier.
        params (Optional[Mapping[str, object]]): Optional format-specific parameters.

    Returns:
        Dict[str, object]: Spec mapping for OSS source IO.
    """
    return _object_spec('oss', 'source', uri=uri, fmt=fmt, params=params)


def oss_sink(
    uri: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build an OSS sink spec.

    Args:
        uri (str): Object store URI.
        fmt (str): Data format identifier.
        params (Optional[Mapping[str, object]]): Optional format-specific parameters.

    Returns:
        Dict[str, object]: Spec mapping for OSS sink IO.
    """
    return _object_spec('oss', 'sink', uri=uri, fmt=fmt, params=params)


def ftp_source(
    uri: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build an FTP source spec.

    Args:
        uri (str): Object store URI.
        fmt (str): Data format identifier.
        params (Optional[Mapping[str, object]]): Optional format-specific parameters.

    Returns:
        Dict[str, object]: Spec mapping for FTP source IO.
    """
    return _object_spec('ftp', 'source', uri=uri, fmt=fmt, params=params)


def ftp_sink(
    uri: str,
    *,
    fmt: str,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build an FTP sink spec.

    Args:
        uri (str): Object store URI.
        fmt (str): Data format identifier.
        params (Optional[Mapping[str, object]]): Optional format-specific parameters.

    Returns:
        Dict[str, object]: Spec mapping for FTP sink IO.
    """
    return _object_spec('ftp', 'sink', uri=uri, fmt=fmt, params=params)
