"""Database-session request lookup helpers.

Responsibility: Read request-bound session and connection objects from the active scope.
Usage: Import when sync or async callers need the currently bound session or connection.
Boundary: Lookup only; no session lifecycle or lease management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_adapters.database.sessions.keys import DEFAULT_CONNECTION_KEY
from di_effect_adapters.database.sessions.keys import DEFAULT_SESSION_KEY
from di_effect_core.scope.builder import context_builder

# ============================================================================
# Public API
# ============================================================================


def get_session(key: str = DEFAULT_SESSION_KEY) -> Optional[object]:
    """Return the current session from the request scope."""
    return context_builder(key).get()


def get_connection(key: str = DEFAULT_CONNECTION_KEY) -> Optional[object]:
    """Return the current connection from the request scope."""
    return context_builder(key).get()
