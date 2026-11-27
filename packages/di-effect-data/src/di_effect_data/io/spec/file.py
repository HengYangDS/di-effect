"""Local-filesystem IO spec helpers.

Responsibility: Build file source/sink specs for pipeline metadata.
Usage: Use when describing local file IO in pipeline specs.
Boundary: No runtime IO behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.io.connectors.semantics import CONNECTOR_FILE
from di_effect_data.io.connectors.semantics import DIRECTION_SINK
from di_effect_data.io.connectors.semantics import DIRECTION_SOURCE
from di_effect_data.io.connectors.semantics import connector_field_key
from di_effect_data.io.connectors.semantics import connector_type_key
from di_effect_data.io.spec.parameters import merge_params

# ============================================================================
# Public API
# ============================================================================


def file_source(
    path: str,
    *,
    fmt: str,
    params: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build a file source spec."""
    return _build_file_spec(DIRECTION_SOURCE, path=path, fmt=fmt, params=params)


def file_sink(
    path: str,
    *,
    fmt: str,
    params: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Build a file sink spec."""
    return _build_file_spec(DIRECTION_SINK, path=path, fmt=fmt, params=params)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_file_spec(
    direction: str,
    *,
    path: str,
    fmt: str,
    params: Mapping[str, object] | None,
) -> dict[str, object]:
    """Build a file-backed IO spec payload."""
    type_key = connector_type_key(direction)
    path_key = connector_field_key(direction, "path")
    format_key = connector_field_key(direction, "format")
    params_key = connector_field_key(direction, "params")
    payload: dict[str, object] = {
        type_key: CONNECTOR_FILE,
        path_key: normalize_non_empty_str(path, field=path_key),
        format_key: normalize_non_empty_str(fmt, field=format_key, lower=True),
    }
    merged = merge_params(params)
    if merged:
        payload[params_key] = merged
    return payload
