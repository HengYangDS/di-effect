"""Metadata merge helpers.

Responsibility: Merge pipeline, step, and default metadata maps.
Usage: Use to build merged metadata snapshots.
Boundary: No registry parsing or validation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Union
from typing import cast

from di_effect_compat.map_backend import MapBackend
from di_effect_compat.map_backend import MapBackend as PMap
from di_effect_compat.map_backend import map_backend as pmap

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
    """Merge metadata with step overrides and optional defaults.

    Args:
        pipeline_meta (Optional[Union[Mapping[str, object], MapBackend[str, object]]]): Pipeline-level metadata.
        step_meta (Optional[Union[Mapping[str, object], MapBackend[str, object]]]): Step-level metadata overrides.
        defaults (Optional[Union[Mapping[str, object], MapBackend[str, object]]]): Optional default metadata.

    Returns:
        PMap[str, object]: Merged metadata snapshot.
    """
    merged: Dict[str, object] = {}

    def _to_dict(
        value: Union[Mapping[str, object], MapBackend[str, object]],
    ) -> Mapping[str, object]:
        to_dict = getattr(value, 'to_dict', None)
        if callable(to_dict):
            return cast(Mapping[str, object], to_dict())
        return dict(value.items())

    if defaults:
        merged.update(_to_dict(defaults))
    if pipeline_meta:
        merged.update(_to_dict(pipeline_meta))
    if step_meta:
        merged.update(_to_dict(step_meta))
    merged_map: PMap[str, object] = pmap(merged)
    return merged_map
