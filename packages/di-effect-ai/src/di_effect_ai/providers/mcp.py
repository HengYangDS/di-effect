"""MCP provider helpers.

Responsibility: Expose AI tool registries through MCP FastMCP servers.
Usage: Import when an AI workflow needs to publish tools over MCP.
Boundary: Provider invocation only; no prompt modeling, registry management, or orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import Optional

from di_effect_ai.providers.dependencies import ai_provider_optional_dependency
from di_effect_ai.providers.registry import PROVIDER_MCP
from di_effect_ai.tooling.registry import ToolRegistry
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_compat.typing.dynamic import as_dynamic
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.core import require_callable
from di_effect_core.optional.core import require_optional

# ============================================================================
# Types and Constants
# ============================================================================

_MCP = ai_provider_optional_dependency(PROVIDER_MCP)

# ============================================================================
# Public API
# ============================================================================


def mcp_register_tools(
    server: object,
    registry: ToolRegistry,
    *,
    mcp_module: Optional[object] = None,
) -> object:
    """Register ToolRegistry entries onto an MCP FastMCP server."""
    _ = mcp_module or _ensure_mcp()
    tool_factory = as_dynamic(
        require_callable(
            getattr(server, 'tool', None),
            message='mcp server tool interface not callable',
        )
    )

    for tool in registry.list_tools():
        decorator: DynamicValue = None
        if getattr(tool, 'description', None):
            try:
                decorator = as_dynamic(tool_factory(name=tool.name, description=tool.description))
            except TypeError:
                decorator = None
        if decorator is None:
            try:
                decorator = as_dynamic(tool_factory(name=tool.name))
            except TypeError:
                decorator = as_dynamic(tool_factory())
        decorator(_wrap_tool(tool))
    return server


def mcp_server_from_registry(
    registry: ToolRegistry,
    *,
    name: str = 'di-effect',
    mcp_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Create an MCP FastMCP server and register tools from a registry."""
    _ = mcp_module or _ensure_mcp()
    try:
        module = importlib.import_module('mcp.server.fastmcp')
    except ImportError as exc:
        raise DependencyError(f'Failed to import mcp.server.fastmcp: {exc}') from exc
    factory = getattr(module, 'FastMCP', None)
    factory = require_callable(factory, message='mcp FastMCP class not callable')
    server = factory(name=name, **kwargs)
    return mcp_register_tools(server, registry, mcp_module=mcp_module)


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_mcp() -> object:
    """Resolve the optional MCP dependency."""
    return require_optional(_MCP, feature='mcp', label='mcp')


def _wrap_tool(tool: DynamicValue) -> object:
    """Wrap a registry tool into an MCP-compatible callable."""
    name = getattr(tool, 'name', 'tool')
    handler: DynamicValue = getattr(tool, 'handler', None)
    description = getattr(tool, 'description', None)

    def wrapper(*args: object, **kwargs: object) -> object:
        if handler is None:
            raise AttributeError('tool handler not found')
        return handler(*args, **kwargs)

    wrapper.__name__ = str(name)
    if description:
        wrapper.__doc__ = str(description)
    if handler is not None:
        wrapper.__annotations__ = getattr(handler, '__annotations__', {})
    return wrapper
