"""Metadata merge helpers.

Responsibility: Merge pipeline, step, and default metadata maps.
Usage: Use to build merged metadata snapshots.
Boundary: No registry parsing, loading, or validation.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from typing import TYPE_CHECKING
from typing import cast

from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import map_backend
from di_effect_data.metadata.normalize import normalize_metadata

if TYPE_CHECKING:
    from collections.abc import Mapping

# ============================================================================
# Public API
# ============================================================================


def merge_metadata(
    pipeline_meta: Mapping[str, object] | MapBackend | None,
    step_meta: Mapping[str, object] | MapBackend | None,
    defaults: Mapping[str, object] | MapBackend | None = None,
) -> MapBackend:
    """Merge metadata with step overrides and optional defaults.

    The defaults are a caller's mapping, so they are normalized here, as spec metadata is where a
    spec is built.
    """
    merged: dict[str, object] = {}

    def _to_dict(
        value: Mapping[str, object] | MapBackend,
    ) -> Mapping[str, object]:
        to_dict = getattr(value, "to_dict", None)
        if callable(to_dict):
            return cast("Mapping[str, object]", to_dict())
        return dict(value.items())

    if defaults:
        merged.update(normalize_metadata(_to_dict(defaults)).to_dict())
    if pipeline_meta:
        merged.update(_to_dict(pipeline_meta))
    if step_meta:
        merged.update(_to_dict(step_meta))
    merged_map: MapBackend = map_backend(merged)
    return merged_map
