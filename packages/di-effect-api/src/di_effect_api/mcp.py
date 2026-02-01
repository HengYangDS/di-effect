"""MCP client helpers."""

from typing import Any
from typing import Optional

from di_effect_core.optional import optional
from di_effect_core.optional import require_optional

MCP = optional('mcp')

__all__ = [
    'mcp_client_session',
]


def _ensure_mcp() -> object:
    return require_optional(MCP, feature='mcp', label='mcp')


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
        raise AttributeError('mcp ClientSession not found')
    return session_cls(read_stream, write_stream)
