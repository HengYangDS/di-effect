"""MCP configuration required-value schema primitives.

Responsibility: Require basic mapping and string values from MCP config payloads.
Usage: Import from MCP target, assembly, runtime-spec, and catalog schema loaders.
Boundary: Pure value checks only; no normalization policy or domain graph assembly.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import cast

from di_effect_core.exceptions.configuration.config import ConfigError

# ============================================================================
# Public API
# ============================================================================


def require_mapping(value: object, *, key: str) -> Mapping[str, object]:
    """Require a mapping payload."""
    if not isinstance(value, Mapping):
        raise ConfigError('Expected mapping', key=key)
    return cast('Mapping[str, object]', value)


def require_mapping_key(
    mapping: Mapping[str, object],
    key: str,
    *,
    context: str = 'MCP config',
) -> object:
    """Return one required mapping value."""
    if key not in mapping:
        raise ConfigError(f'Missing {context} key', key=key)
    return mapping[key]


def require_non_empty_str(value: object, *, key: str) -> str:
    """Require a non-empty string payload."""
    if not isinstance(value, str) or not value.strip():
        raise ConfigError('Expected non-empty string', key=key)
    return value.strip()
