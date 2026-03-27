"""Header parsing and normalization utilities.

Responsibility: Normalize header mappings into typed structures so inputs stay canonical.
Usage: Use when extracting IDs or metadata from headers.
Boundary: No HTTP framework integration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'coerce_header_value',
    'find_header_value',
    'header_mapping_from',
    'iter_headers',
    'normalize_header_name',
]

# ============================================================================
# Types and Constants
# ============================================================================

_HEADER_MAPPING_EXCEPTIONS = (TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


def normalize_header_name(name: str) -> str:
    """Normalize a header name for comparisons.

    Args:
        name (str): Header name to normalize.

    Returns:
        str: Lowercased, non-empty header name.
    """
    return normalize_non_empty_str(name, field='header', lower=True)


def coerce_header_value(value: Any, field: str) -> Optional[str]:
    """Coerce a header value to a normalized string.

    Args:
        value (Any): Header value to coerce.
        field (str): Field name used in error messages.

    Returns:
        Optional[str]: Normalized string value or None when empty.

    Raises:
        TypeError: If the value is not str/bytes.
    """
    if value is None:
        return None
    if isinstance(value, bytes):
        value = value.decode(DEFAULT_ENCODING)
    if not isinstance(value, str):
        raise TypeError(f'{field} header must be str or bytes')
    return normalize_optional_str(value, field=field)


def iter_headers(headers: Optional[Mapping[object, Any]]) -> Iterable[Tuple[object, Any]]:
    """Return an iterable of header items.

    Args:
        headers (Optional[Mapping[object, Any]]): Mapping of header keys to values.

    Returns:
        Iterable[Tuple[object, Any]]: Iterable of header (key, value) pairs.
    """
    if not headers:
        return []
    return list(headers.items())


def find_header_value(headers: Optional[Mapping[object, Any]], name: str) -> Optional[Any]:
    """Find a header value by name (case-insensitive).

    Args:
        headers (Optional[Mapping[object, Any]]): Mapping of header keys to values.
        name (str): Header name to search for.

    Returns:
        Optional[Any]: Matching header value or None if missing.
    """
    normalized = normalize_header_name(name)
    for key, value in iter_headers(headers):
        header_key = key.decode(DEFAULT_ENCODING) if isinstance(key, bytes) else key
        if isinstance(header_key, str) and header_key.lower() == normalized:
            return value
    return None


def header_mapping_from(headers: Any) -> Optional[Mapping[object, Any]]:
    """Normalize input to a mapping of header keys to values.

    Args:
        headers (Any): Header mapping or iterable of pairs.

    Returns:
        Optional[Mapping[object, Any]]: Mapping of headers or None when input is invalid.
    """
    if not headers:
        return None
    if isinstance(headers, Mapping):
        return headers
    try:
        return dict(headers)
    except _HEADER_MAPPING_EXCEPTIONS:
        return None
