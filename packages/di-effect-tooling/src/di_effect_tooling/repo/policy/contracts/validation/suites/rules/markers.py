"""Marker validation-suite rule model.

Responsibility: define marker-presence rule declarations for loaded text surfaces.
Usage: import from validation-suite declarations that pin required source markers.
Boundary: data model only; no validation execution, source reads, or policy loading.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class MarkerRule:
    """Required marker contract for one text content set."""

    content_key: str
    label: str
    required_markers: Sequence[str]
