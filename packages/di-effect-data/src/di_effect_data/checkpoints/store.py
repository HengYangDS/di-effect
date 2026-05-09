"""Checkpoint store contracts.

Responsibility: Define the checkpoint store interface shared by store backends.
Usage: Import from concrete checkpoint store implementations and resolution helpers.
Boundary: Contract only; no backend-specific I/O or store validation helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

# ============================================================================
# Public API
# ============================================================================


class CheckpointStore:
    """Abstract checkpoint store interface."""

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        """Load a checkpoint payload by key."""
        raise NotImplementedError

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        """Persist a checkpoint payload by key."""
        raise NotImplementedError
