"""DolphinDB source-handler construction.

Responsibility: Build DolphinDB source handlers for database connector registration.
Usage: Internal to `di_effect_data.io.connectors.registration.database.dolphindb.register`.
Boundary: No public registration API ownership.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_adapters.database.dolphindb.sessions.protocol import DolphinDbClient
from di_effect_data.io.connectors.database.dolphindb.source import read_dolphindb_source
from di_effect_data.io.runtime.handlers import SourceHandler

# ============================================================================
# Public API
# ============================================================================


def build_dolphindb_source_handler(
    *,
    client: Optional[DolphinDbClient] = None,
    reader: Optional[SourceHandler] = None,
) -> SourceHandler:
    """Build one DolphinDB source handler."""
    if reader is not None:
        return reader

    def _read(meta: Mapping[str, object]) -> object:
        return read_dolphindb_source(meta, client=client)

    return _read
