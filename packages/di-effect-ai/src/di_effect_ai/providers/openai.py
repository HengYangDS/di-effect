"""OpenAI provider helpers.

Responsibility: Execute OpenAI chat completions through the modern client interface.
Usage: Import when an AI workflow needs direct OpenAI chat completion calls.
Boundary: Provider invocation only; no prompt modeling, registry management, or orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_ai.providers.dependencies import ai_provider_optional_dependency
from di_effect_ai.providers.registry import PROVIDER_OPENAI
from di_effect_core.optional.core import require_callable

# ============================================================================
# Types and Constants
# ============================================================================

_OPENAI = ai_provider_optional_dependency(PROVIDER_OPENAI)

# ============================================================================
# Public API
# ============================================================================


def openai_chat_completion(
    messages: Sequence[Mapping[str, object]],
    *,
    model: str,
    openai_module: Optional[object] = None,
    client: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Create a chat completion using the OpenAI chat interface."""
    module = openai_module or _OPENAI.require('openai')
    active_client = client or _resolve_openai_client(module)
    chat = getattr(active_client, 'chat', None)
    completions = getattr(chat, 'completions', None) if chat is not None else None
    create = getattr(completions, 'create', None) if completions is not None else None
    create = require_callable(create, message='openai chat completion interface not found')
    return create(model=model, messages=list(messages), **kwargs)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_openai_client(module: object) -> object:
    """Resolve an OpenAI-compatible client object."""
    factory = getattr(module, 'OpenAI', None)
    if callable(factory):
        return require_callable(factory, message='openai client factory')()
    return module
