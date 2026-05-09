"""IO manager helpers for the binlog CDC PIT example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.connectors.registration.database.dolphindb.register import (
    register_dolphindb_io,
)
from di_effect_data.io.connectors.registration.filesystem.binlog import register_binlog_io
from di_effect_data.io.connectors.registration.filesystem.local import register_file_io
from di_effect_data.io.runtime.manager import IOManager
from examples._runtime.io import build_io_manager

# ============================================================================
# Private Helpers
# ============================================================================


def _build_io_manager() -> IOManager:
    """Build io manager."""
    return build_io_manager(register_binlog_io, register_dolphindb_io, register_file_io)
