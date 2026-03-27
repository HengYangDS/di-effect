"""HTTP API IO spec helpers.

Responsibility: Build HTTP API source specs for pipeline metadata.
Usage: Use when describing API sources in pipeline specs.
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
    'api_source',
]

# ============================================================================
# Public API
# ============================================================================


def api_source(
    url: str,
    *,
    fmt: Optional[str] = None,
    params: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build an API source spec.

    Args:
        url (str): API endpoint URL.
        fmt (Optional[str]): Optional format identifier.
        params (Optional[Mapping[str, object]]): Optional parameter mapping.

    Returns:
        Dict[str, object]: Source spec mapping.
    """
    payload: Dict[str, object] = {
        'source.type': 'api',
        'source.url': normalize_non_empty_str(url, field='source.url'),
    }
    if fmt is not None:
        payload['source.format'] = normalize_non_empty_str(fmt, field='source.format', lower=True)
    merged = _merge_params(params)
    if merged:
        payload['source.params'] = merged
    return payload
