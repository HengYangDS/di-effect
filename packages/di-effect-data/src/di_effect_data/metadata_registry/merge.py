"""Metadata merge helpers.

Responsibility: Merge pipeline, step, and default metadata maps.
Usage: Use to build merged metadata snapshots.
Boundary: No registry parsing or validation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Union

from di_effect_compat.map_backend import MapBackend
from di_effect_core.collections.pmap import PMap
from di_effect_core.collections.pmap import pmap

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'merge_metadata',
]

# ============================================================================
# Public API
# ============================================================================


def merge_metadata(
    pipeline_meta: Optional[Union[Mapping[str, object], MapBackend[str, object]]],
    step_meta: Optional[Union[Mapping[str, object], MapBackend[str, object]]],
    defaults: Optional[Union[Mapping[str, object], MapBackend[str, object]]] = None,
) -> PMap[str, object]:
    """Merge metadata with step overrides and optional defaults."""
    merged = {}

    def _to_dict(
        value: Union[Mapping[str, object], MapBackend[str, object]],
    ) -> Mapping[str, object]:
        to_dict = getattr(value, 'to_dict', None)
        return to_dict() if callable(to_dict) else value

    if defaults:
        merged.update(_to_dict(defaults))
    if pipeline_meta:
        merged.update(_to_dict(pipeline_meta))
    if step_meta:
        merged.update(_to_dict(step_meta))
    return pmap(merged)
