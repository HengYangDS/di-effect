"""HTTP connector-registration helpers.

Responsibility: Register HTTP API-backed IO handlers on an IOManager.
Usage: Import when wiring HTTP API connector support.
Boundary: No object-store, database, local file, or Redis connector registration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_data.io.connectors.network.api.source import read_api_source
from di_effect_data.io.connectors.semantics import CONNECTOR_API
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Public API
# ============================================================================


def register_api_io(
    io_manager: IOManager,
    *,
    httpx_module: Optional[object] = None,
) -> None:
    """Register HTTP API source handler on an IOManager."""

    def _read(meta: Mapping[str, object]) -> object:
        return read_api_source(meta, httpx_module=httpx_module)

    io_manager.register_source(CONNECTOR_API, _read)
