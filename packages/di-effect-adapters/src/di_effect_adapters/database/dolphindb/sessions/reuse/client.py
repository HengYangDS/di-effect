"""DolphinDB pooled client surface.

Responsibility: Run DolphinDB scripts through a self-managed session-reuse pool.
Usage: Use when script execution should borrow sessions from a reuse pool.
Boundary: No pool construction, DI wiring, or vendor-native pool integration.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from attrs import frozen

from di_effect_adapters.database.dolphindb.script import run_dolphindb_script
from di_effect_adapters.database.dolphindb.sessions.reuse.pool import DolphinDbSessionReusePool

# ============================================================================
# Public API
# ============================================================================


@frozen
class DolphinDbSessionReuseClient:
    """DolphinDB client backed by self-managed session reuse."""

    pool: DolphinDbSessionReusePool

    def run_script(
        self,
        script_path: str,
        params: Mapping[str, object],
        *,
        data: object | None = None,
    ) -> object:
        """Run a DolphinDB script using a pooled session."""
        with self.pool.session_scope() as session:
            return run_dolphindb_script(session, script_path, params, data=data)
