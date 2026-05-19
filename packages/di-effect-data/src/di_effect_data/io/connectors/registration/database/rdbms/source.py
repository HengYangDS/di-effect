"""RDBMS source-handler construction.

Responsibility: Build RDBMS source handlers for database connector registration.
Usage: Internal to `di_effect_data.io.connectors.registration.database.rdbms.register`.
Boundary: No public registration API ownership.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_data.io.connectors.database.rdbms.source import read_rdbms_source
from di_effect_data.io.runtime.handlers import SourceHandler

# ============================================================================
# Public API
# ============================================================================


def build_rdbms_source_handler(
    *,
    executor: object | None = None,
    sqlalchemy_module: object | None = None,
) -> SourceHandler:
    """Build one RDBMS source handler."""

    def _read(meta: Mapping[str, object]) -> object:
        return read_rdbms_source(meta, executor=executor, sqlalchemy_module=sqlalchemy_module)

    return _read
