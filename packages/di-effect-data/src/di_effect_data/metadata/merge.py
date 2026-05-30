"""Metadata merge helpers.

Responsibility: Merge pipeline, step, and default metadata maps.
Usage: Use to build merged metadata snapshots.
Boundary: No registry parsing, loading, or validation.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from collections.abc import Mapping
from typing import cast

from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import map_backend

# ============================================================================
# Public API
# ============================================================================


def merge_metadata(
    pipeline_meta: Mapping[str, object] | MapBackend | None,
    step_meta: Mapping[str, object] | MapBackend | None,
    defaults: Mapping[str, object] | MapBackend | None = None,
) -> MapBackend:
    """Merge metadata with step overrides and optional defaults."""
    merged: dict[str, object] = {}

    def _to_dict(
        value: Mapping[str, object] | MapBackend,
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
    merged_map: MapBackend = map_backend(merged)
    return merged_map
