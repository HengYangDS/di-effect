"""DolphinDB source-handler construction.

Responsibility: Build DolphinDB source handlers for database connector registration.
Usage: Internal to `di_effect_data.io.connectors.registration.database.dolphindb.register`.
Boundary: No public registration API ownership.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_adapters.database.dolphindb.sessions.protocol import DolphinDbClient
from di_effect_data.io.connectors.database.dolphindb.source import read_dolphindb_source
from di_effect_data.io.runtime.handlers import SourceHandler

# ============================================================================
# Public API
# ============================================================================


def build_dolphindb_source_handler(
    *,
    client: DolphinDbClient | None = None,
    reader: SourceHandler | None = None,
) -> SourceHandler:
    """Build one DolphinDB source handler."""
    if reader is not None:
        return reader

    def _read(meta: Mapping[str, object]) -> object:
        return read_dolphindb_source(meta, client=client)

    return _read
