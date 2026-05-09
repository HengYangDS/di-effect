"""MCP configuration validation schema primitives.

Responsibility: Validate aliases, allowed keys, required keys, and schema versions.
Usage: Import from MCP target, assembly, runtime-spec, and catalog schema loaders.
Boundary: Pure validation only; no normalization policy or domain graph assembly.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_core.exceptions.configuration.config import ConfigError

# ============================================================================
# Public API
# ============================================================================


def validate_aliases(
    aliases: Mapping[str, str],
    canonical_values: Mapping[str, object],
    *,
    conflict_message: str,
    missing_message: str,
) -> None:
    """Validate that aliases do not collide with and only point at canonical values."""
    for alias_name, canonical_name in aliases.items():
        if alias_name in canonical_values:
            raise ConfigError(conflict_message, key='aliases', alias=alias_name)
        if canonical_name not in canonical_values:
            raise ConfigError(
                missing_message,
                key='aliases',
                alias=alias_name,
                canonical=canonical_name,
            )


def validate_mapping_keys(
    mapping: Mapping[str, object],
    allowed_keys: Sequence[str],
    *,
    context: str,
    required_keys: Optional[Sequence[str]] = None,
) -> None:
    """Validate allowed and required mapping keys."""
    allowed = set(allowed_keys)
    required = allowed_keys if required_keys is None else required_keys
    for key in mapping:
        if key not in allowed:
            raise ConfigError(f'Unknown {context} key', key=key)
    for key in required:
        if key not in mapping:
            raise ConfigError(f'Missing {context} key', key=key)


def normalize_schema_version(
    value: object,
    *,
    supported: Sequence[int],
    context: str,
    actual_field: str = 'actual',
) -> int:
    """Validate one integer schema version."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f'{context} schema_version must be an integer', key='schema_version')
    if value not in supported:
        fields = {
            'key': 'schema_version',
            'expected': ','.join(str(item) for item in supported),
            actual_field: str(value),
        }
        raise ConfigError(f'Unsupported {context} schema_version', **fields)
    return value
