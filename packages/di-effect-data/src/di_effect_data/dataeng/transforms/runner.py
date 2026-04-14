"""Transform execution helpers.

Responsibility: Run ordered transforms and capture outputs.
Usage: Call run_transforms with data and steps.
Boundary: No external orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Iterable
from typing import List

from di_effect_data.dataeng.transforms.results import TransformReport
from di_effect_data.dataeng.transforms.results import TransformResult
from di_effect_data.dataeng.transforms.step import TransformStep

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'run_transforms',
]

# ============================================================================
# Public API
# ============================================================================


def run_transforms(data: Any, steps: Iterable[TransformStep]) -> TransformReport:
    """Run all transforms in order and capture step outputs.

    Args:
        data (Any): Initial input passed to the first transform step.
        steps (Iterable[TransformStep]): Ordered transform steps to execute.

    Returns:
        TransformReport: Aggregated transform report with the final output and step results.
    """
    current = data
    results: List[TransformResult] = []
    for step in steps:
        current = step.apply(current)
        results.append(TransformResult(step.name, current, dict(step.metadata)))
    return TransformReport(current, tuple(results))
