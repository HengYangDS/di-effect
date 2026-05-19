"""Task-execution store-path model.

Responsibility: Define the explicit store-path overrides used for execution mutations.
Usage: Import when redirecting execution registry writes in tests or specialized flows.
Boundary: Model declaration only; no store access or transition logic.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskExecutionStorePaths:
    """Stable store-path projection for one execution-registry mutation."""

    root: Path | None = None
    current_root: Path | None = None
    registry_path: Path | None = None
    lock_path: Path | None = None


def normalize_task_execution_store_paths(
    store: TaskExecutionStorePaths | None = None,
) -> TaskExecutionStorePaths:
    """Return the normalized store-path projection for one execution mutation."""
    candidate = store or TaskExecutionStorePaths()
    return TaskExecutionStorePaths(
        root=candidate.root,
        current_root=candidate.current_root,
        registry_path=candidate.registry_path,
        lock_path=candidate.lock_path,
    )
