"""Redis IO spec helpers.

Responsibility: Build Redis source specs for pipeline metadata.
Usage: Use when describing Redis sources in pipeline specs.
Boundary: No runtime IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io_spec._shared import _merge_params

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'redis_source',
]

# ============================================================================
# Public API
# ============================================================================


def redis_source(
    uri: str,
    *,
    match: Optional[str] = None,
    decode: Optional[bool] = None,
    count: Optional[int] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build a Redis source spec payload.

    Args:
        uri (str): Redis connection URI.
        match (Optional[str]): Key match pattern.
        decode (Optional[bool]): Whether to decode string values.
        count (Optional[int]): SCAN count hint.
        params (Optional[Mapping[str, object]]): Additional parameters for the source.

    Returns:
        Dict[str, object]: Redis source spec payload.
    """
    payload: Dict[str, object] = {
        'source.type': 'redis',
        'source.uri': normalize_non_empty_str(uri, field='source.uri'),
    }
    merged = _merge_params(
        params,
        match=match,
        decode=decode,
        count=count,
    )
    if merged:
        payload['source.params'] = merged
    return payload
