"""Local-file connector-registration helpers.

Responsibility: Register local-file IO handlers on an IOManager.
Usage: Import when wiring local-file connector support.
Boundary: No binlog, database, object-store, HTTP API, or Redis registration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_data.io.connectors.files.local import read_file_source
from di_effect_data.io.connectors.files.local import write_file_sink
from di_effect_data.io.connectors.semantics import CONNECTOR_FILE
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Public API
# ============================================================================


def register_file_io(
    io_manager: IOManager,
    *,
    pandas_module: Optional[object] = None,
    polars_module: Optional[object] = None,
    arrow_module: Optional[object] = None,
) -> None:
    """Register file IO handlers on an IOManager."""

    def _read(meta: Mapping[str, object]) -> object:
        return read_file_source(
            meta,
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )

    def _write(meta: Mapping[str, object], data: object) -> object:
        return write_file_sink(
            meta,
            data,
            pandas_module=pandas_module,
            polars_module=polars_module,
            arrow_module=arrow_module,
        )

    io_manager.register_source(CONNECTOR_FILE, _read)
    io_manager.register_sink(CONNECTOR_FILE, _write)
