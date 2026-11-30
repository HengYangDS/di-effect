"""DolphinDB session wrapper surface.

Responsibility: Wrap one DolphinDB session as a stable client object.
Usage: Use when an existing session should expose the canonical client methods.
Boundary: Session protocol and factory selection live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint
from di_effect_adapters.database.dolphindb.config.connection.profile import DdbConnectionConfig
from di_effect_adapters.database.dolphindb.config.resolution import resolve_ddb_connection_config
from di_effect_adapters.database.dolphindb.script import run_dolphindb_inline
from di_effect_adapters.database.dolphindb.script import run_dolphindb_script
from di_effect_adapters.database.dolphindb.sessions.factory import create_dolphindb_session

# ============================================================================
# Public API
# ============================================================================


class DolphinDbSession:
    """DolphinDB session wrapper implementing DolphinDbClient."""

    def __init__(
        self,
        config: DdbConnectionConfig | DdbEndpoint | str,
        user: str | None = None,
        password: str | None = None,
        *,
        session: object | None = None,
        module: object | None = None,
    ) -> None:
        """Initialize a DolphinDB session wrapper."""
        self._config = resolve_ddb_connection_config(config, user=user, password=password)
        if session is None:
            session = create_dolphindb_session(
                self._config,
                module=module,
            )
        self.session = session

    def run_script(
        self,
        script_path: str,
        params: Mapping[str, object] | None = None,
        *,
        data: object | None = None,
    ) -> object:
        """Run a script file on the session; a script without a result returns `None`."""
        return run_dolphindb_script(self.session, script_path, params, data=data)

    def run_inline(
        self,
        script: str,
        params: Mapping[str, object] | None = None,
        *,
        data: object | None = None,
    ) -> object:
        """Run inline DolphinDB script text; a script without a result returns `None`."""
        return run_dolphindb_inline(self.session, script, params, data=data)
