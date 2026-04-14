"""IO helpers for the DolphinDB memmap example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io_runtime import IOManager
from di_effect_data.memmap.io import register_memmap_io
from di_effect_data.dataeng.io_connectors.registry import register_dolphindb_io

# ============================================================================
# Helpers
# ============================================================================


def _build_io_manager(reader, np) -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_dolphindb_io(manager, reader=reader)
    register_memmap_io(manager, module=np)
    return manager
