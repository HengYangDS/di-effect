"""Optional adapters for AI providers.

Responsibility: Adapt optional adapters for AI providers.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import Any
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_ai.tools import ToolRegistry
from di_effect_core.exceptions.optional import DependencyError
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable
from di_effect_core.optional.core import require_optional

# ============================================================================
# Dependency Guard
# ============================================================================

_OPENAI = optional('openai')
_LANGCHAIN = optional('langchain')
_LLAMA_INDEX = optional('llama-index', import_path='llama_index')
_MCP = optional('mcp')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'langchain_invoke',
    'llama_index_chat',
    'llama_index_query',
    'mcp_register_tools',
    'mcp_server_from_registry',
    'openai_chat_completion',
]

# ============================================================================
# Public API
# ============================================================================


def openai_chat_completion(
    messages: Sequence[Mapping[str, Any]],
    *,
    model: str,
    openai_module: Optional[object] = None,
    client: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a chat completion using OpenAI client/module."""
    module = openai_module or _OPENAI.require('openai')
    active_client = client or _resolve_openai_client(module)
    chat = getattr(active_client, 'chat', None)
    completions = getattr(chat, 'completions', None) if chat is not None else None
    create = getattr(completions, 'create', None) if completions is not None else None
    create = require_callable(create, message='openai chat completion interface not found')
    return create(model=model, messages=list(messages), **kwargs)


def langchain_invoke(
    runnable: Any,
    payload: Any,
    *,
    config: Optional[Mapping[str, Any]] = None,
    langchain_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Invoke a LangChain runnable with a minimal interface contract."""
    _ = langchain_module or _LANGCHAIN.require('langchain')
    invoke = _optional_callable(getattr(runnable, 'invoke', None), message='langchain invoke')
    if invoke is not None:
        if config is None:
            return invoke(payload, **kwargs)
        return invoke(payload, config=config, **kwargs)
    run = _optional_callable(getattr(runnable, 'run', None), message='langchain run')
    if run is not None:
        return run(payload, **kwargs)
    runnable_fn = _optional_callable(runnable, message='langchain runnable interface not found')
    if runnable_fn is not None:
        return runnable_fn(payload, **kwargs)
    raise AttributeError('langchain runnable interface not found')


def llama_index_query(
    engine: Any,
    query: Any,
    *,
    llama_index_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Execute a LlamaIndex query against a query engine."""
    _ = llama_index_module or _LLAMA_INDEX.require('llama_index')
    method = getattr(engine, 'query', None)
    method = require_callable(method, message='llama-index query interface not found')
    return method(query, **kwargs)


def llama_index_chat(
    engine: Any,
    message: Any,
    *,
    llama_index_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Execute a LlamaIndex chat call against a chat engine."""
    _ = llama_index_module or _LLAMA_INDEX.require('llama_index')
    method = getattr(engine, 'chat', None)
    method = require_callable(method, message='llama-index chat interface not found')
    return method(message, **kwargs)


def mcp_register_tools(
    server: Any,
    registry: ToolRegistry,
    *,
    mcp_module: Optional[object] = None,
) -> Any:
    """Register ToolRegistry entries onto an MCP FastMCP server."""
    _ = mcp_module or _ensure_mcp()
    tool_factory = getattr(server, 'tool', None)
    tool_factory = require_callable(tool_factory, message='mcp server tool interface not callable')

    for tool in registry.list_tools():
        decorator = None
        if getattr(tool, 'description', None):
            try:
                decorator = tool_factory(name=tool.name, description=tool.description)
            except TypeError:
                decorator = None
        if decorator is None:
            try:
                decorator = tool_factory(name=tool.name)
            except TypeError:
                decorator = tool_factory()
        decorator(_wrap_tool(tool))
    return server


def mcp_server_from_registry(
    registry: ToolRegistry,
    *,
    name: str = 'di-effect',
    mcp_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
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


def _resolve_openai_client(module: object) -> object:
    """Resolve openai client."""
    factory = _optional_callable(getattr(module, 'OpenAI', None), message='openai client factory')
    if factory is not None:
        return factory()
    return module


def _ensure_mcp() -> object:
    """Ensure mcp."""
    return require_optional(_MCP, feature='mcp', label='mcp')


def _optional_callable(
    value: Any,
    *,
    message: str,
) -> Optional[Callable[..., Any]]:
    """Return a callable or None for optional call paths."""
    if value is None:
        return None
    try:
        return require_callable(value, message=message)
    except AttributeError:
        return None


def _wrap_tool(tool: object) -> Any:
    """Wrap tool."""
    name = getattr(tool, 'name', 'tool')
    handler = getattr(tool, 'handler', None)
    description = getattr(tool, 'description', None)

    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if handler is None:
            raise AttributeError('tool handler not found')
        return handler(*args, **kwargs)

    wrapper.__name__ = str(name)
    if description:
        wrapper.__doc__ = str(description)
    if handler is not None:
        wrapper.__annotations__ = getattr(handler, '__annotations__', {})
    return wrapper
