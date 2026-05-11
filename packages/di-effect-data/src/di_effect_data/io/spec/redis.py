"""Redis cache IO spec helpers.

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
from di_effect_data.io.connectors.semantics import CONNECTOR_REDIS
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TYPE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_URI_KEY
from di_effect_data.io.spec.parameters import merge_params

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
    """Build a Redis source spec payload."""
    payload: Dict[str, object] = {
        SOURCE_TYPE_KEY: CONNECTOR_REDIS,
        SOURCE_URI_KEY: normalize_non_empty_str(uri, field=SOURCE_URI_KEY),
    }
    merged = merge_params(
        params,
        match=match,
        decode=decode,
        count=count,
    )
    if merged:
        payload[SOURCE_PARAMS_KEY] = merged
    return payload
