"""MCP client helpers.

Responsibility: Adapt MCP client helpers.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable
from di_effect_core.optional.core import require_optional

# ============================================================================
# Dependency Guard
# ============================================================================

_MCP = optional('mcp')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'mcp_client_session',
]

# ============================================================================
# Public API
# ============================================================================


def mcp_client_session(
    read_stream: Any,
    write_stream: Any,
    *,
    mcp_module: Optional[object] = None,
) -> Any:
    """Create an MCP ``ClientSession`` from paired streams.

    Args:
        read_stream (Any): Read stream consumed by the session.
        write_stream (Any): Write stream consumed by the session.
        mcp_module (Optional[object]): Optional module override for testing.

    Returns:
        Any: MCP client session instance.
    """
    module = mcp_module or _ensure_mcp()
    session_cls = getattr(module, 'ClientSession', None)
    session_cls = require_callable(session_cls, message='mcp ClientSession not callable')
    return session_cls(read_stream, write_stream)


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_mcp() -> object:
    """Resolve the optional MCP dependency.

    Returns:
        object: Imported MCP module handle.
    """
    return require_optional(_MCP, feature='mcp', label='mcp')
