"""Transform result definitions for canonical data workflows.

Responsibility: Define transform result data structures.
Usage: Use results to report transform outputs.
Boundary: No execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import Any

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class TransformResult:
    """Result of running a single transform step."""

    name: str
    data: Any
    metadata: Mapping[str, Any] = field(factory=dict)


@frozen
class TransformReport:
    """Aggregated transform results."""

    output: Any
    steps: tuple[TransformResult, ...] = field(factory=tuple)
