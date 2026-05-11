"""Canonical AI provider dependency registry.

Responsibility: hold optional SDK facts for AI provider adapters and MCP tool publication.
Usage: import from provider helpers, optional dependency tests, and pyproject drift tests.
Boundary: static dependency metadata only; no provider SDK imports or prompt/runtime behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor
from di_effect_core.optional.registry import registry_ids
from di_effect_core.optional.registry import registry_record
from di_effect_core.optional.registry import registry_requirement

# ============================================================================
# Types and Constants
# ============================================================================

PROVIDER_LANGCHAIN = 'langchain'
PROVIDER_LLAMA_INDEX = 'llama-index'
PROVIDER_MCP = 'mcp'
PROVIDER_OPENAI = 'openai'

# ============================================================================
# Public API
# ============================================================================


@frozen
class AiProviderDependency:
    """AI provider optional dependency descriptor."""

    provider_id: str
    package: OptionalDependencyDescriptor
    capabilities: Tuple[str, ...]


def provider_ids() -> Tuple[str, ...]:
    """Return canonical AI provider ids."""
    return registry_ids(_PROVIDERS)


def provider_descriptor(provider: str) -> AiProviderDependency:
    """Return one AI provider dependency descriptor."""
    return registry_record(_PROVIDERS, provider, field='provider')


def provider_requirement(provider: str) -> str:
    """Return the optional dependency requirement for one AI provider."""
    return registry_requirement(_PROVIDERS, provider, field='provider')


# ============================================================================
# Module State
# ============================================================================

_PROVIDERS: Mapping[str, AiProviderDependency] = {
    PROVIDER_LANGCHAIN: AiProviderDependency(
        provider_id=PROVIDER_LANGCHAIN,
        package=ecosystem_optional_dependency_descriptor(
            'langchain',
            dependency_id=PROVIDER_LANGCHAIN,
            optional_extra=PROVIDER_LANGCHAIN,
        ),
        capabilities=('runnable.invoke', 'runnable.run'),
    ),
    PROVIDER_LLAMA_INDEX: AiProviderDependency(
        provider_id=PROVIDER_LLAMA_INDEX,
        package=ecosystem_optional_dependency_descriptor(
            'llama-index',
            dependency_id=PROVIDER_LLAMA_INDEX,
            optional_extra=PROVIDER_LLAMA_INDEX,
        ),
        capabilities=('query-engine.query', 'chat-engine.chat'),
    ),
    PROVIDER_MCP: AiProviderDependency(
        provider_id=PROVIDER_MCP,
        package=ecosystem_optional_dependency_descriptor(
            'mcp',
            dependency_id=PROVIDER_MCP,
            optional_extra=PROVIDER_MCP,
        ),
        capabilities=('tool.registry.publish', 'fastmcp.server'),
    ),
    PROVIDER_OPENAI: AiProviderDependency(
        provider_id=PROVIDER_OPENAI,
        package=ecosystem_optional_dependency_descriptor(
            'openai',
            dependency_id=PROVIDER_OPENAI,
            optional_extra=PROVIDER_OPENAI,
        ),
        capabilities=('chat.completions.create',),
    ),
}
