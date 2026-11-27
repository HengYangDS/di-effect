"""Policy-resolution lower-bound helpers.

Responsibility: Apply deterministic lower-bound rules across overlapping policy metadata values.
Usage: Internal to policy step-resolution logic.
Boundary: No metadata merging, issue emission, or orchestration behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from typing import TYPE_CHECKING
from typing import cast

if TYPE_CHECKING:
    from collections.abc import Mapping

    from di_effect_core.runtime.maps.backend import MapBackend

# ============================================================================
# Types and Constants
# ============================================================================

_MIN_POLICY_KEYS: tuple[str, ...] = (
    "resource.concurrency",
    "cache.ttl_s",
    "sla.max_duration_s",
    "obs.freshness_sla_s",
    "backfill.max_runs",
)

# ============================================================================
# Public API
# ============================================================================


def is_numeric_policy_value(value: object) -> bool:
    """Return whether a value is an int or float but not bool."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def apply_policy_lower_bounds(
    merged: Mapping[str, object] | MapBackend,
    pipeline_meta: Mapping[str, object],
    step_meta: Mapping[str, object],
) -> dict[str, object]:
    """Apply lower-bound overrides for overlapping numeric policy values."""
    to_dict = getattr(merged, "to_dict", None)
    if callable(to_dict):
        payload = to_dict()
        if isinstance(payload, dict):
            resolved = payload
        else:
            resolved = dict(cast("Mapping[str, object]", merged))
    else:
        resolved = dict(cast("Mapping[str, object]", merged))
    for key in _MIN_POLICY_KEYS:
        pipeline_value = pipeline_meta.get(key)
        step_value = step_meta.get(key)
        if is_numeric_policy_value(pipeline_value) and is_numeric_policy_value(step_value):
            left = cast("float", pipeline_value)
            right = cast("float", step_value)
            resolved[key] = min(left, right)
    return resolved
