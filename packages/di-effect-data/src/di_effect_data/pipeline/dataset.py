"""Dataset identifier helpers for pipeline metadata.

Responsibility: Define dataset identifier helpers for pipeline metadata.
Usage: Use when defining or composing pipeline specs or plans.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Sequence
from typing import Tuple

if TYPE_CHECKING:
    from di_effect_data.pipeline.spec.core import StepSpec

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

_DATASET_PREFIX = 'ds://'

# ============================================================================
# Private Helpers
# ============================================================================


def _is_dataset_id(value: str) -> bool:
    """Return whether a value is a dataset ID.

    Args:
        value (str): Value to inspect.

    Returns:
        bool: True when the value uses the dataset prefix.
    """
    return bool(value) and value.startswith(_DATASET_PREFIX)


def _collect_dataset_ids(steps: Sequence['StepSpec']) -> Tuple[str, ...]:
    """Collect dataset IDs referenced by steps.

    Args:
        steps (Sequence[StepSpec]): Step specifications to inspect.

    Returns:
        Tuple[str, ...]: Sorted dataset IDs referenced by the steps.
    """
    dataset_ids = set()
    for step in steps:
        for dataset_id in (*step.inputs, *step.outputs):
            if _is_dataset_id(dataset_id):
                dataset_ids.add(dataset_id)
    return tuple(sorted(dataset_ids))
