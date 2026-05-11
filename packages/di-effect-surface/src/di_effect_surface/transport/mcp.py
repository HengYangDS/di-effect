"""MCP transport helpers for the shared invocation surface.

Responsibility: Create MCP client sessions through the canonical surface package.
Usage: Use when opening client sessions against MCP servers.
Boundary: No orchestration or lifecycle management beyond session construction.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.optional.core import require_callable
from di_effect_core.optional.core import require_optional
from di_effect_surface.transport.dependencies import transport_optional_dependency
from di_effect_surface.transport.registry import TRANSPORT_MCP

# ============================================================================
# Types and Constants
# ============================================================================

_MCP = transport_optional_dependency(TRANSPORT_MCP)

# ============================================================================
# Public API
# ============================================================================


def mcp_client_session(
    read_stream: object,
    write_stream: object,
    *,
    mcp_module: Optional[object] = None,
) -> object:
    """Create an MCP ``ClientSession`` from paired streams."""
    module = mcp_module or _ensure_mcp()
    session_cls = require_callable(
        getattr(module, 'ClientSession', None),
        message='mcp ClientSession not callable',
    )
    return session_cls(read_stream, write_stream)


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_mcp() -> object:
    """Resolve the optional MCP dependency."""
    return require_optional(_MCP, feature='mcp', label='mcp')
