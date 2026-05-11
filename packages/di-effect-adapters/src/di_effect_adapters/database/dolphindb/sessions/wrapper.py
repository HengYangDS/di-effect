"""DolphinDB session wrapper surface.

Responsibility: Wrap one DolphinDB session as a stable client object.
Usage: Use when an existing session should expose the canonical client methods.
Boundary: Session protocol and factory selection live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Union

from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint
from di_effect_adapters.database.dolphindb.config.connection.profile import DdbConnectionConfig
from di_effect_adapters.database.dolphindb.config.resolution import resolve_ddb_connection_config
from di_effect_adapters.database.dolphindb.script import call_with_params
from di_effect_adapters.database.dolphindb.script import resolve_run_inline
from di_effect_adapters.database.dolphindb.script import run_dolphindb_script
from di_effect_adapters.database.dolphindb.sessions.factory import create_dolphindb_session

# ============================================================================
# Public API
# ============================================================================


class DolphinDbSession:
    """DolphinDB session wrapper implementing DolphinDbClient."""

    def __init__(
        self,
        config: Union[DdbConnectionConfig, DdbEndpoint, str],
        user: Optional[str] = None,
        password: Optional[str] = None,
        *,
        session: Optional[object] = None,
        module: Optional[object] = None,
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
        params: Optional[Mapping[str, object]] = None,
    ) -> object:
        """Run a script file on the session."""
        return run_dolphindb_script(self.session, script_path, params=params)

    def run_inline(
        self,
        script: str,
        params: Optional[Mapping[str, object]] = None,
    ) -> object:
        """Run inline DolphinDB script text."""
        run_inline = resolve_run_inline(self.session)
        payload = call_with_params(run_inline, script, params or {})
        if payload is not None:
            return payload
        raise RuntimeError('DolphinDB did not return a result')
