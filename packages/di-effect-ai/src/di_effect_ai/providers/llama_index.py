"""LlamaIndex provider helpers.

Responsibility: Execute LlamaIndex query and chat calls against minimal engine contracts.
Usage: Import when an AI workflow needs direct LlamaIndex engine invocation.
Boundary: Provider invocation only; no prompt modeling, registry management, or orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_ai.providers.dependencies import ai_provider_optional_dependency
from di_effect_ai.providers.registry import PROVIDER_LLAMA_INDEX
from di_effect_core.optional.core import require_callable

# ============================================================================
# Types and Constants
# ============================================================================

_LLAMA_INDEX = ai_provider_optional_dependency(PROVIDER_LLAMA_INDEX)

# ============================================================================
# Public API
# ============================================================================


def llama_index_query(
    engine: object,
    query: object,
    *,
    llama_index_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Execute a LlamaIndex query against a query engine."""
    _ = llama_index_module or _LLAMA_INDEX.require('llama_index')
    method = getattr(engine, 'query', None)
    method = require_callable(method, message='llama-index query interface not found')
    return method(query, **kwargs)


def llama_index_chat(
    engine: object,
    message: object,
    *,
    llama_index_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Execute a LlamaIndex chat call against a chat engine."""
    _ = llama_index_module or _LLAMA_INDEX.require('llama_index')
    method = getattr(engine, 'chat', None)
    method = require_callable(method, message='llama-index chat interface not found')
    return method(message, **kwargs)
