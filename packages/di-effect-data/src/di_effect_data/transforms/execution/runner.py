"""Transform execution helpers for canonical data workflows.

Responsibility: Run ordered transforms and capture outputs.
Usage: Call run_transforms with data and steps in canonical data workflows.
Boundary: No external orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import List

from di_effect_data.transforms.execution.report import TransformReport
from di_effect_data.transforms.execution.report import TransformResult
from di_effect_data.transforms.step import TransformStep

# ============================================================================
# Public API
# ============================================================================


def run_transforms(data: object, steps: Iterable[TransformStep]) -> TransformReport:
    """Run all transforms in order and capture step outputs."""
    current = data
    results: List[TransformResult] = []
    for step in steps:
        current = step.apply(current)
        results.append(TransformResult(step.name, current, dict(step.metadata)))
    return TransformReport(current, tuple(results))
