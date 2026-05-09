"""MCP configuration normalization schema primitives.

Responsibility: Normalize MCP config strings, string collections, aliases, and JSON values.
Usage: Import from MCP target, assembly, runtime-spec, and catalog schema loaders.
Boundary: Pure normalization only; no required-value checks or domain graph assembly.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_mapping
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_non_empty_str

# ============================================================================
# Public API
# ============================================================================


def normalize_optional_str(value: object) -> Optional[str]:
    """Normalize one optional string token."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ConfigError('Expected string value')
    token = value.strip()
    return token or None


def normalize_optional_str_tuple(
    value: object,
    *,
    key: str,
    lower: bool = False,
) -> Tuple[str, ...]:
    """Normalize one optional list of strings, skipping duplicates."""
    if value is None:
        return ()
    return normalize_str_tuple(value, key=key, lower=lower, duplicate_policy='skip')


def normalize_name_list(value: object, *, key: str) -> Tuple[str, ...]:
    """Normalize one required list of lower-cased names."""
    return normalize_str_tuple(
        value,
        key=key,
        lower=True,
        required=True,
        duplicate_policy='error',
    )


def normalize_optional_name_list(value: object, *, key: str) -> Tuple[str, ...]:
    """Normalize one optional list of case-preserved names."""
    if value is None:
        return ()
    return normalize_str_tuple(value, key=key, duplicate_policy='error')


def normalize_optional_lower_name_list(value: object, *, key: str) -> Tuple[str, ...]:
    """Normalize one optional list of lower-cased names."""
    if value is None:
        return ()
    return normalize_str_tuple(value, key=key, lower=True, duplicate_policy='error')


def normalize_str_tuple(
    value: object,
    *,
    key: str,
    lower: bool = False,
    required: bool = False,
    duplicate_policy: str = 'allow',
) -> Tuple[str, ...]:
    """Normalize one list of non-empty strings."""
    if not isinstance(value, list):
        raise ConfigError('Expected list of strings', key=key)
    values = []
    seen = set()
    for raw_value in value:
        token = require_non_empty_str(raw_value, key=key)
        if lower:
            token = token.lower()
        if duplicate_policy != 'allow' and token in seen:
            if duplicate_policy == 'skip':
                continue
            raise ConfigError('Duplicate name in list', key=key, value=token)
        seen.add(token)
        values.append(token)
    if required and not values:
        raise ConfigError('List must not be empty', key=key)
    return tuple(values)


def normalize_aliases(value: object) -> Dict[str, str]:
    """Normalize one lower-cased alias mapping."""
    payload = require_mapping(value, key='aliases')
    aliases: Dict[str, str] = {}
    for alias_name, canonical_name in payload.items():
        alias = require_non_empty_str(alias_name, key='aliases').lower()
        canonical = require_non_empty_str(canonical_name, key='aliases').lower()
        if alias in aliases:
            raise ConfigError('Duplicate alias', key='aliases', alias=alias)
        aliases[alias] = canonical
    return aliases


def normalize_json_value(value: object, *, key: str) -> object:
    """Normalize one JSON-serializable MCP config value."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (str, int, float)):
        return value
    if isinstance(value, list):
        return [normalize_json_value(item, key=key) for item in value]
    if isinstance(value, Mapping):
        normalized: Dict[str, object] = {}
        for raw_key, raw_item in value.items():
            item_key = require_non_empty_str(raw_key, key=key)
            normalized[item_key] = normalize_json_value(raw_item, key=f'{key}.{item_key}')
        return normalized
    raise ConfigError('Expected JSON-serializable value', key=key)
