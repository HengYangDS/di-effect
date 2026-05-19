"""HTTP API IO spec helpers.

Responsibility: Build HTTP API source specs for pipeline metadata.
Usage: Use when describing API sources in pipeline specs.
Boundary: No runtime IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.semantics import CONNECTOR_API
from di_effect_data.io.connectors.semantics import SOURCE_FORMAT_KEY
from di_effect_data.io.connectors.semantics import SOURCE_PARAMS_KEY
from di_effect_data.io.connectors.semantics import SOURCE_TYPE_KEY
from di_effect_data.io.connectors.semantics import SOURCE_URL_KEY
from di_effect_data.io.spec.parameters import merge_params

# ============================================================================
# Public API
# ============================================================================


def api_source(
    url: str,
    *,
    fmt: str | None = None,
    params: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build an API source spec."""
    payload: dict[str, object] = {
        SOURCE_TYPE_KEY: CONNECTOR_API,
        SOURCE_URL_KEY: normalize_non_empty_str(url, field=SOURCE_URL_KEY),
    }
    if fmt is not None:
        payload[SOURCE_FORMAT_KEY] = normalize_non_empty_str(
            fmt,
            field=SOURCE_FORMAT_KEY,
            lower=True,
        )
    merged = merge_params(params)
    if merged:
        payload[SOURCE_PARAMS_KEY] = merged
    return payload
