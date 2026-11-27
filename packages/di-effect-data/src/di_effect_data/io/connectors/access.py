"""Connector metadata access helpers.

Responsibility: resolve required path values and parameter maps from connector metadata.
Usage: import when connectors read canonical metadata fields such as `source.path` or
`source.params`.
Boundary: no transport behavior, backend-specific defaults, or filesystem IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import MutableMapping
from typing import cast

from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Public API
# ============================================================================


def resolve_params(metadata: Mapping[str, object], key: str) -> MutableMapping[str, object]:
    """Resolve connector parameters from metadata."""
    params = metadata.get(key)
    if params is None:
        return {}
    if not isinstance(params, Mapping):
        raise TypeError(f"{key} must be a mapping")
    params_mapping = cast("Mapping[object, object]", params)
    return {str(param_key): param_value for param_key, param_value in params_mapping.items()}


def require_path(metadata: Mapping[str, object], key: str) -> str:
    """Resolve one required, non-empty path value from metadata."""
    return normalize_non_empty_str(metadata.get(key), field=key)
