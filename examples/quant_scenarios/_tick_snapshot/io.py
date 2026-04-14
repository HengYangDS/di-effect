"""IO helpers for the tick snapshot example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io_runtime import IOManager
from di_effect_data.dataeng.io_connectors.registry import register_file_io

# ============================================================================
# Helpers
# ============================================================================


def _build_io_manager() -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_file_io(manager)
    return manager
