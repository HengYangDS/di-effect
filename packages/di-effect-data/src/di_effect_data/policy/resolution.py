"""Policy metadata resolution helpers.

Responsibility: Define policy metadata resolution helpers.
Usage: Use when evaluating or registering rules.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union
from typing import cast

from di_effect_compat.map_backend import MapBackend
from di_effect_core.collections.pmap import PMap
from di_effect_core.collections.pmap import pmap
from di_effect_core.diagnostics.validation import issue
from di_effect_data.metadata_registry.constants import LEVEL_ERROR
from di_effect_data.metadata_registry.constants import LEVEL_WARNING
from di_effect_data.metadata_registry.merge import merge_metadata

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MIN_POLICY_KEYS',
    'resolve_step_metadata',
]

# ============================================================================
# Types and Constants
# ============================================================================

MIN_POLICY_KEYS: Tuple[str, ...] = (
    'resource.concurrency',
    'cache.ttl_s',
    'sla.max_duration_s',
    'obs.freshness_sla_s',
    'backfill.max_runs',
)

# ============================================================================
# Public API
# ============================================================================


def resolve_step_metadata(
    pipeline_meta: Optional[Mapping[str, object]],
    step_meta: Optional[Mapping[str, object]],
    *,
    defaults: Optional[Mapping[str, object]] = None,
    step_timeout_s: Optional[int] = None,
    strict: bool = False,
) -> Tuple[PMap[str, object], list]:
    """Resolve policy metadata and apply conflict rules.

    Returns:
        (resolved_metadata, issues)
    """
    pipeline_meta = pipeline_meta or {}
    step_meta = step_meta or {}
    merged = merge_metadata(pipeline_meta, step_meta, defaults=defaults)
    resolved = _apply_lower_bounds(merged, pipeline_meta, step_meta)
    issues = []
    level = LEVEL_ERROR if strict else LEVEL_WARNING

    backfill_runs = resolved.get('backfill.max_runs')
    concurrency = resolved.get('resource.concurrency')
    if _is_number(backfill_runs) and _is_number(concurrency):
        backfill_value = cast(float, backfill_runs)
        concurrency_value = cast(float, concurrency)
        if backfill_value > concurrency_value:
            resolved['backfill.max_runs'] = concurrency
        issues.append(
            issue(
                level=level,
                message='backfill.max_runs exceeds resource.concurrency; using lower value',
                key='backfill.max_runs',
            )
        )

    sla_max = resolved.get('sla.max_duration_s')
    if _is_number(sla_max) and step_timeout_s is not None:
        sla_value = cast(float, sla_max)
        if sla_value > step_timeout_s:
            resolved['sla.max_duration_s'] = step_timeout_s
        issues.append(
            issue(
                level=level,
                message='sla.max_duration_s exceeds step timeout; using lower value',
                key='sla.max_duration_s',
            )
        )

    if (
        resolved.get('trigger.type') == 'event'
        and 'backfill.window' in resolved
        and 'backfill.event_window' in resolved
    ):
        resolved.pop('backfill.window', None)

    return pmap(resolved), issues


# ============================================================================
# Private Helpers
# ============================================================================


def _is_number(value: object) -> bool:
    """Return whether number."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _apply_lower_bounds(
    merged: Union[Mapping[str, object], MapBackend[str, object]],
    pipeline_meta: Mapping[str, object],
    step_meta: Mapping[str, object],
) -> Dict[str, object]:
    """Apply lower bounds."""
    to_dict = getattr(merged, 'to_dict', None)
    if callable(to_dict):
        payload = to_dict()
        if isinstance(payload, dict):
            resolved = payload
        else:
            resolved = dict(cast(Mapping[str, object], merged))
    else:
        resolved = dict(cast(Mapping[str, object], merged))
    for key in MIN_POLICY_KEYS:
        pipeline_value = pipeline_meta.get(key)
        step_value = step_meta.get(key)
        if _is_number(pipeline_value) and _is_number(step_value):
            left = cast(float, pipeline_value)
            right = cast(float, step_value)
            resolved[key] = min(left, right)
    return resolved
