"""Task-execution store-path model.

Responsibility: Define the explicit store-path overrides used for execution mutations.
Usage: Import when redirecting execution registry writes in tests or specialized flows.
Boundary: Model declaration only; no store access or transition logic.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskExecutionStorePaths:
    """Stable store-path projection for one execution-registry mutation."""

    root: Optional[Path] = None
    current_root: Optional[Path] = None
    registry_path: Optional[Path] = None
    lock_path: Optional[Path] = None


def normalize_task_execution_store_paths(
    store: Optional[TaskExecutionStorePaths] = None,
) -> TaskExecutionStorePaths:
    """Return the normalized store-path projection for one execution mutation."""
    candidate = store or TaskExecutionStorePaths()
    return TaskExecutionStorePaths(
        root=candidate.root,
        current_root=candidate.current_root,
        registry_path=candidate.registry_path,
        lock_path=candidate.lock_path,
    )
