"""Header parsing helpers owned by di-effect-core.

Responsibility: Normalize header mappings so invocation helpers stay transport-neutral.
Usage: Import from runtime invocation modules that need case-insensitive header access.
Boundary: Pure normalization helpers only; no framework integration or higher-level package deps.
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
# Types and Constants
# ============================================================================

_HEADER_MAPPING_EXCEPTIONS = (TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


def normalize_header_name(name: str) -> str:
    """Normalize a header name for comparisons."""
    return normalize_non_empty_str(name, field='header', lower=True)


def coerce_header_value(value: Any, field: str) -> Optional[str]:
    """Coerce a header value to a normalized string."""
    if value is None:
        return None
    if isinstance(value, bytes):
        value = value.decode(DEFAULT_ENCODING)
    if not isinstance(value, str):
        raise TypeError(f'{field} header must be str or bytes')
    return normalize_optional_str(value, field=field)


def iter_headers(headers: Optional[Mapping[object, Any]]) -> Iterable[Tuple[object, Any]]:
    """Return an iterable of header items."""
    if not headers:
        return []
    return list(headers.items())


def find_header_value(headers: Optional[Mapping[object, Any]], name: str) -> Optional[Any]:
    """Find a header value by name using case-insensitive matching."""
    normalized = normalize_header_name(name)
    for key, value in iter_headers(headers):
        header_key = key.decode(DEFAULT_ENCODING) if isinstance(key, bytes) else key
        if isinstance(header_key, str) and header_key.lower() == normalized:
            return value
    return None


def header_mapping_from(headers: Any) -> Optional[Mapping[object, Any]]:
    """Normalize one header container to a mapping."""
    if not headers:
        return None
    if isinstance(headers, Mapping):
        return headers
    try:
        return dict(headers)
    except _HEADER_MAPPING_EXCEPTIONS:
        return None
