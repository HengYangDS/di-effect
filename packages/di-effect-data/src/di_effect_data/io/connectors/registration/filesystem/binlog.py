"""Binlog connector-registration helpers.

Responsibility: Register binlog source handlers on an IOManager.
Usage: Import when wiring binlog ingestion support.
Boundary: No local-file, database, object-store, HTTP API, or Redis registration.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_data.io.connectors.files.binlog import read_binlog_source
from di_effect_data.io.connectors.semantics import CONNECTOR_BINLOG
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Public API
# ============================================================================


def register_binlog_io(io_manager: IOManager) -> None:
    """Register binlog source handler on an IOManager."""

    def _read(meta: Mapping[str, object]) -> object:
        return read_binlog_source(meta)

    io_manager.register_source(CONNECTOR_BINLOG, _read)
