"""Dataset identifier helpers for pipeline metadata."""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Sequence
from typing import Tuple

if TYPE_CHECKING:
    from di_effect_data.pipeline import StepSpec

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_collect_dataset_ids',
    '_is_dataset_id',
]

# ============================================================================
# Types and Constants
# ============================================================================

_DATASET_PREFIX = 'ds://'

# ============================================================================
# Private Helpers
# ============================================================================


def _is_dataset_id(value: str) -> bool:
    return bool(value) and value.startswith(_DATASET_PREFIX)


def _collect_dataset_ids(steps: Sequence['StepSpec']) -> Tuple[str, ...]:
    dataset_ids = set()
    for step in steps:
        for dataset_id in (*step.inputs, *step.outputs):
            if _is_dataset_id(dataset_id):
                dataset_ids.add(dataset_id)
    return tuple(sorted(dataset_ids))
