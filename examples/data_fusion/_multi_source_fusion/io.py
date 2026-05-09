"""IO helpers for the multi-source fusion example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.connectors.registration.database.dolphindb.register import (
    register_dolphindb_io,
)
from di_effect_data.io.connectors.registration.database.rdbms.register import register_rdbms_io
from di_effect_data.io.connectors.registration.filesystem.local import register_file_io
from di_effect_data.io.runtime.manager import IOManager
from examples._runtime.io import build_io_manager

# ============================================================================
# Private Helpers
# ============================================================================


def _build_io_manager() -> IOManager:
    """Build io manager."""
    return build_io_manager(register_rdbms_io, register_file_io, register_dolphindb_io)
