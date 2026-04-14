"""IO manager helpers for the binlog CDC PIT example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io_runtime import IOManager
from di_effect_data.dataeng.io_connectors.registry import register_binlog_io
from di_effect_data.dataeng.io_connectors.registry import register_dolphindb_io
from di_effect_data.dataeng.io_connectors.registry import register_file_io

# ============================================================================
# Helpers
# ============================================================================


def _build_io_manager() -> IOManager:
    """Build io manager."""
    manager = IOManager()
    register_binlog_io(manager)
    register_dolphindb_io(manager)
    register_file_io(manager)
    return manager
