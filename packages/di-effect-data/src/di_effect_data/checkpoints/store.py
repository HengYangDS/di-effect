"""Checkpoint store contracts.

Responsibility: Define the checkpoint store interface shared by store backends.
Usage: Import from concrete checkpoint store implementations and resolution helpers.
Boundary: Contract only; no backend-specific I/O or store validation helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from abc import ABC
from abc import abstractmethod
from typing import Mapping
from typing import Optional

# ============================================================================
# Public API
# ============================================================================


class CheckpointStore(ABC):
    """Abstract checkpoint store interface."""

    @abstractmethod
    def load(self, key: str) -> Optional[Mapping[str, object]]:
        """Load a checkpoint payload by key."""

    @abstractmethod
    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        """Persist a checkpoint payload by key."""
