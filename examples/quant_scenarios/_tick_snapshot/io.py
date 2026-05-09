"""IO helpers for the tick snapshot example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.connectors.registration.filesystem.local import register_file_io
from di_effect_data.io.runtime.manager import IOManager
from examples._runtime.io import build_io_manager

# ============================================================================
# Private Helpers
# ============================================================================


def _build_io_manager() -> IOManager:
    """Build io manager."""
    return build_io_manager(register_file_io)
