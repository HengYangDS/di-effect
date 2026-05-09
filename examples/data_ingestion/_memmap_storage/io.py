"""IO helpers for the memmap storage example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.memmap.runtime.io import register_memmap_io
from examples._runtime.io import build_io_manager

# ============================================================================
# Private Helpers
# ============================================================================


def _build_io_manager(np: object) -> IOManager:
    """Build io manager."""
    return build_io_manager(lambda manager: register_memmap_io(manager, module=np))
