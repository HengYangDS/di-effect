"""DolphinDB client protocol surface.

Responsibility: Define the minimal client protocol shared by wrappers and pooled clients.
Usage: Import when accepting any DolphinDB client-like dependency.
Boundary: Protocol contract only; no session creation, wrapping, or pooling behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping

from typing_extensions import Protocol

# ============================================================================
# Protocols
# ============================================================================


class DolphinDbClient(Protocol):
    """Minimal DolphinDB client protocol."""

    def run_script(self, script_path: str, params: Mapping[str, object]) -> object:
        """Run a DolphinDB script."""
