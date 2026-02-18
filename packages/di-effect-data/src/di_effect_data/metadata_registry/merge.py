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

from pyrsistent import pmap
from pyrsistent.typing import PMap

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
    pipeline_meta: Optional[Mapping[str, object]],
    step_meta: Optional[Mapping[str, object]],
    defaults: Optional[Mapping[str, object]] = None,
) -> PMap[str, object]:
    """Merge metadata with step overrides and optional defaults."""
    merged = {}
    if defaults:
        merged.update(defaults)
    if pipeline_meta:
        merged.update(pipeline_meta)
    if step_meta:
        merged.update(step_meta)
    return pmap(merged)
