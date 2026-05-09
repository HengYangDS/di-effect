"""MCP server optional dependency loading.

Responsibility: resolve FastMCP or provide a fail-closed runtime stub when unavailable.
Usage: server modules call fastmcp() while constructing their MCP app.
Boundary: optional dependency handling only; server checkout and routing live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import Callable
from typing import TypeVar
from typing import cast

from typing_extensions import Protocol

# ============================================================================
# Types and Constants
# ============================================================================

_ToolFunc = TypeVar('_ToolFunc', bound=Callable[..., object])

# ============================================================================
# Protocols
# ============================================================================


class FastMCPServer(Protocol):
    """Minimal FastMCP server surface used by repository MCP servers."""

    def tool(self, *args: object, **kwargs: object) -> Callable[[_ToolFunc], _ToolFunc]:
        """Return a decorator registering an MCP tool."""

    def run(self) -> None:
        """Run the MCP server."""


# ============================================================================
# Public API
# ============================================================================


def fastmcp(app_name: str, json_response: bool = True) -> FastMCPServer:
    """Resolve a FastMCP instance or stub."""
    try:
        server_module = cast(object, importlib.import_module('mcp.server'))
        fastmcp_module = getattr(server_module, 'fastmcp', None)
    except ImportError:  # pragma: no cover - optional dependency
        fastmcp_module = None

    if fastmcp_module is None:

        class _FastMCPStub:
            """Fallback stub when the MCP dependency is unavailable."""

            def __init__(self, _name: str, **_kwargs: object) -> None:
                """Handle the init helper logic."""
                self._error = 'Missing dependency: install "mcp" to run MCP servers.'

            def tool(self, *_args: object, **_kwargs: object) -> Callable[[_ToolFunc], _ToolFunc]:
                """Return a pass-through decorator for tool registration."""

                def decorator(func: _ToolFunc) -> _ToolFunc:
                    """Return the decorator result."""
                    return func

                return decorator

            def run(self) -> None:
                """Run the command workflow."""
                raise SystemExit(self._error)

        fast_mcp_cls = _FastMCPStub
    else:
        fast_mcp_cls = fastmcp_module.FastMCP

    return cast(FastMCPServer, fast_mcp_cls(app_name, json_response=json_response))
