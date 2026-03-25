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
    """Create a chat completion using the OpenAI chat interface.

    Args:
        messages (Sequence[Mapping[str, Any]]): Chat messages forwarded to the client.
        model (str): Model name used for the completion request.
        openai_module (Optional[object]): Optional module override for testing.
        client (Optional[object]): Optional pre-built client override.
        **kwargs (Any): Extra keyword arguments forwarded to ``create``.

    Returns:
        Any: Provider response returned by the OpenAI client.
    """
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
    """Invoke a LangChain runnable with a minimal interface contract.

    Args:
        runnable (Any): Runnable object or callable to invoke.
        payload (Any): Input payload passed to the runnable.
        config (Optional[Mapping[str, Any]]): Optional LangChain config mapping.
        langchain_module (Optional[object]): Optional module override for testing.
        **kwargs (Any): Extra keyword arguments forwarded to the runnable.

    Returns:
        Any: Provider-specific runnable result.

    Raises:
        AttributeError: If the runnable does not expose a supported invocation interface.
    """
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
    """Execute a LlamaIndex query against a query engine.

    Args:
        engine (Any): Query engine instance exposing ``query``.
        query (Any): Query payload forwarded to the engine.
        llama_index_module (Optional[object]): Optional module override for testing.
        **kwargs (Any): Extra keyword arguments forwarded to ``query``.

    Returns:
        Any: Provider-specific query response.
    """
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
    """Execute a LlamaIndex chat call against a chat engine.

    Args:
        engine (Any): Chat engine instance exposing ``chat``.
        message (Any): Message payload forwarded to the engine.
        llama_index_module (Optional[object]): Optional module override for testing.
        **kwargs (Any): Extra keyword arguments forwarded to ``chat``.

    Returns:
        Any: Provider-specific chat response.
    """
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
    """Register ToolRegistry entries onto an MCP FastMCP server.

    Args:
        server (Any): MCP server instance exposing a ``tool`` decorator factory.
        registry (ToolRegistry): Registry whose tool definitions should be attached.
        mcp_module (Optional[object]): Optional module override for testing.

    Returns:
        Any: The same server instance after tool registration.
    """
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
    """Create an MCP FastMCP server and register tools from a registry.

    Args:
        registry (ToolRegistry): Registry whose tools should be exposed.
        name (str): Server name passed to ``FastMCP``.
        mcp_module (Optional[object]): Optional module override for testing.
        **kwargs (Any): Extra keyword arguments forwarded to ``FastMCP``.

    Returns:
        Any: Configured MCP server instance.

    Raises:
        DependencyError: If the FastMCP server implementation cannot be imported.
    """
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
    """Resolve an OpenAI-compatible client object.

    Args:
        module (object): Imported OpenAI module or compatible shim.

    Returns:
        object: Client instance when a factory is available, otherwise the module itself.
    """
    factory = _optional_callable(getattr(module, 'OpenAI', None), message='openai client factory')
    if factory is not None:
        return factory()
    return module


def _ensure_mcp() -> object:
    """Resolve the optional MCP dependency.

    Returns:
        object: Imported MCP module handle.
    """
    return require_optional(_MCP, feature='mcp', label='mcp')


def _optional_callable(
    value: Any,
    *,
    message: str,
) -> Optional[Callable[..., Any]]:
    """Return a callable or ``None`` for optional call paths.

    Args:
        value (Any): Candidate callable object.
        message (str): Error context used when validation fails.

    Returns:
        Optional[Callable[..., Any]]: Callable value or ``None`` when unavailable.
    """
    if value is None:
        return None
    try:
        return require_callable(value, message=message)
    except AttributeError:
        return None


def _wrap_tool(tool: object) -> Any:
    """Wrap a registry tool into an MCP-compatible callable.

    Args:
        tool (object): Registry tool carrying metadata and a handler.

    Returns:
        Any: Callable wrapper decorated with tool metadata when available.
    """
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
