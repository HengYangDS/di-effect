"""Transform result definitions for canonical data workflows.

Responsibility: Define transform result data structures.
Usage: Use results to report transform outputs.
Boundary: No execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen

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
    steps: Tuple[TransformResult, ...] = field(factory=tuple)
