"""Dataset identifier helpers for pipeline metadata.

Responsibility: Define dataset identifier helpers for pipeline metadata.
Usage: Use when defining or composing pipeline specs or plans.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from typing import TYPE_CHECKING

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Types and Constants
# ============================================================================

_DATASET_PREFIX = "ds://"

# ============================================================================
# Public API
# ============================================================================


def is_dataset_id(value: str) -> bool:
    """Return whether a value is a dataset ID."""
    return bool(value) and value.startswith(_DATASET_PREFIX)


def collect_dataset_ids(steps: Sequence["StepSpec"]) -> tuple[str, ...]:
    """Collect dataset IDs referenced by steps."""
    dataset_ids = set()
    for step in steps:
        for dataset_id in (*step.inputs, *step.outputs):
            if is_dataset_id(dataset_id):
                dataset_ids.add(dataset_id)
    return tuple(sorted(dataset_ids))
