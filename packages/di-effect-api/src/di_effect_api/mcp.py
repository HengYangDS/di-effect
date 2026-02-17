"""MCP client helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.optional import optional
from di_effect_core.optional import require_optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'mcp_client_session',
]

# ============================================================================
# Types and Constants
# ============================================================================

_MCP = optional('mcp')

# ============================================================================
# Public API
# ============================================================================


def mcp_client_session(
    read_stream: Any,
    write_stream: Any,
    *,
    mcp_module: Optional[object] = None,
) -> Any:
    """Create an MCP ClientSession from read/write streams."""
    module = mcp_module or _ensure_mcp()
    session_cls = getattr(module, 'ClientSession', None)
    if not callable(session_cls):
        raise AttributeError('mcp ClientSession not callable')  # noqa: TRY004
    return session_cls(read_stream, write_stream)


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_mcp() -> object:
    return require_optional(_MCP, feature='mcp', label='mcp')
