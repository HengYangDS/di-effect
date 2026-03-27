"""Transform result definitions.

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

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TransformResult',
    'TransformReport',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class TransformResult:
    """Result of running a single transform step.

    Attributes:
        name (str): Transform step name.
        data (Any): Output produced by the transform step.
        metadata (Mapping[str, Any]): Metadata emitted by the transform step.
    """

    name: str
    data: Any
    metadata: Mapping[str, Any] = field(factory=dict)


@frozen
class TransformReport:
    """Aggregated transform results.

    Attributes:
        output (Any): Final transform output after all steps complete.
        steps (Tuple[TransformResult, ...]): Per-step transform results in execution order.
    """

    output: Any
    steps: Tuple[TransformResult, ...] = field(factory=tuple)
