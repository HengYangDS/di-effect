"""IO helpers for the multi-source fusion example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io_runtime import IOManager
from di_effect_data.dataeng.io_connectors.registry import register_dolphindb_io
from di_effect_data.dataeng.io_connectors.registry import register_file_io
from di_effect_data.dataeng.io_connectors.registry import register_rdbms_io

# ============================================================================
# Helpers
# ============================================================================


def _build_io_manager() -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_rdbms_io(manager)
    register_file_io(manager)
    register_dolphindb_io(manager)
    return manager
