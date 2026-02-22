"""IO helpers for the memmap storage example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io_runtime import IOManager
from di_effect_data.memmap.io import register_memmap_io

# ============================================================================
# Helpers
# ============================================================================


def _build_io_manager(np) -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_memmap_io(manager, module=np)
    return manager
