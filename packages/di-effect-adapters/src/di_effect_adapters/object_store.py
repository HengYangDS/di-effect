"""Provider-neutral object-store adapter helpers.

Responsibility: Provide reusable object-store URI and payload helpers.
Usage: Use when object-store adapters share URI parsing and payload coercion.
Boundary: No provider-specific SDK calls or credential resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple
from urllib.parse import urlparse

from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'coerce_object_payload_bytes',
    'parse_object_store_uri',
    'read_object_payload_bytes',
]

# ============================================================================
# Public API
# ============================================================================


def parse_object_store_uri(uri: str, *, scheme: str) -> Tuple[str, str]:
    """Parse one object-store URI into bucket and key.

    Args:
        uri (str): Input URI.
        scheme (str): Required URI scheme.

    Returns:
        Tuple[str, str]: Parsed bucket and key.

    Raises:
        ValueError: Raised when the URI is invalid.
    """
    normalized_scheme = normalize_non_empty_str(scheme, field='scheme')
    normalized_uri = normalize_non_empty_str(uri, field=f'{normalized_scheme} uri')
    parsed = urlparse(normalized_uri)
    if parsed.scheme != normalized_scheme:
        raise ValueError(f'{normalized_scheme} uri must start with {normalized_scheme}://')
    bucket = parsed.netloc
    key = parsed.path.lstrip('/')
    if not bucket or not key:
        raise ValueError(f'{normalized_scheme} uri must include bucket and key')
    return bucket, key


def coerce_object_payload_bytes(value: object) -> bytes:
    """Coerce one object payload into bytes.

    Args:
        value (object): Input payload value.

    Returns:
        bytes: Normalized payload bytes.

    Raises:
        TypeError: Raised when the payload cannot be coerced.
    """
    if isinstance(value, bytes):
        return value
    if isinstance(value, bytearray):
        return bytes(value)
    if isinstance(value, memoryview):
        return value.tobytes()
    if isinstance(value, str):
        return value.encode('utf-8')
    raise TypeError('payload must be bytes or str')


def read_object_payload_bytes(value: object) -> bytes:
    """Read one object payload source into bytes.

    Args:
        value (object): Input payload source or readable object.

    Returns:
        bytes: Normalized payload bytes.
    """
    reader = getattr(value, 'read', None)
    payload = reader() if callable(reader) else value
    return coerce_object_payload_bytes(payload)
