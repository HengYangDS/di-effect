"""Checkpoint store validation helpers.

Responsibility: Validate checkpoint payload shapes shared by concrete stores.
Usage: Import when a checkpoint store persists or loads mapping payloads.
Boundary: No storage backend IO or store selection logic.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from typing import cast

# ============================================================================
# Public API
# ============================================================================


def require_checkpoint_mapping(value: object, *, message: str) -> Mapping[str, object]:
    """Ensure a checkpoint payload value is a mapping."""
    if not isinstance(value, MappingABC):
        raise TypeError(message)
    return cast("Mapping[str, object]", value)
