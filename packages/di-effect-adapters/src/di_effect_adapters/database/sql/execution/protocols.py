"""SQL execution protocols.

Responsibility: Define the minimal executor protocol used by SQL step dispatch.
Usage: Import for typing when adapters accept execute/fetch path executors.
Boundary: No SQL loading, mode resolution, or runtime parameter assembly.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping

from typing_extensions import Protocol

# ============================================================================
# Protocols
# ============================================================================


class SqlExecutor(Protocol):
    """Minimal SQL executor protocol."""

    def execute_path(self, path: str, params: Mapping[str, object]) -> object:
        """Execute SQL from a file path."""

    def fetch_path(self, path: str, params: Mapping[str, object]) -> object:
        """Fetch results from SQL in a file path."""
