"""DuckDB source-handler construction.

Responsibility: Build DuckDB source handlers for database connector registration.
Usage: Internal to `di_effect_data.io.connectors.registration.database.duckdb.register`.
Boundary: No public registration API ownership.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_data.io.connectors.database.duckdb.source import read_duckdb_source
from di_effect_data.io.runtime.handlers import SourceHandler

# ============================================================================
# Public API
# ============================================================================


def build_duckdb_source_handler(
    *,
    module: Optional[object] = None,
) -> SourceHandler:
    """Build one DuckDB source handler."""

    def _read(meta: Mapping[str, object]) -> object:
        return read_duckdb_source(meta, module=module)

    return _read
