"""Repo payload access helpers.

Responsibility: normalize dynamic mapping and payload-backed source access.
Usage: import before reading fields from JSON-like repo contract payloads.
Boundary: shape access only; no contract-specific normalization or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import Dict
from typing import Mapping
from typing import cast

# ============================================================================
# Types and Constants
# ============================================================================

MISSING = object()

# ============================================================================
# Public API
# ============================================================================


def mapping_copy(value: object) -> Dict[str, object]:
    """Return a string-keyed mapping copy or an empty mapping."""
    if not isinstance(value, MappingABC):
        return {}
    value_mapping = cast(Mapping[object, object], value)
    return {str(key): item for key, item in value_mapping.items()}


def payload_mapping(source: object, *, payload_key: str = 'payload') -> Dict[str, object]:
    """Return the explicit payload mapping from a mapping or object source."""
    if isinstance(source, MappingABC):
        return mapping_copy(mapping_copy(source).get(payload_key))
    payload = getattr(source, payload_key, MISSING)
    return mapping_copy(payload)


def source_mapping(
    source: object,
    key: str,
    *,
    payload_key: str = 'payload',
) -> Dict[str, object]:
    """Return one nested mapping from direct source fields or payload fields."""
    if isinstance(source, MappingABC):
        return nested_mapping(mapping_copy(source), key, payload_key=payload_key)
    direct = getattr(source, key, MISSING)
    if isinstance(direct, MappingABC):
        return mapping_copy(direct)
    payload = getattr(source, payload_key, MISSING)
    if isinstance(payload, MappingABC):
        return nested_mapping(mapping_copy(payload), key, payload_key=payload_key)
    return {}


def source_value(
    source: object,
    key: str,
    *,
    payload_key: str = 'payload',
    nested_key: str = '',
) -> object:
    """Return one source field value or ``MISSING``."""
    if isinstance(source, MappingABC):
        return mapping_value(
            mapping_copy(source),
            key,
            payload_key=payload_key,
            nested_key=nested_key,
        )
    direct = getattr(source, key, MISSING)
    if direct is not MISSING:
        return direct
    if nested_key:
        nested = getattr(source, nested_key, MISSING)
        if isinstance(nested, MappingABC):
            return mapping_value(
                mapping_copy(nested),
                key,
                payload_key=payload_key,
                nested_key=nested_key,
            )
    payload = getattr(source, payload_key, MISSING)
    if isinstance(payload, MappingABC):
        return mapping_value(
            mapping_copy(payload),
            key,
            payload_key=payload_key,
            nested_key=nested_key,
        )
    return MISSING


def source_field_present(
    source: object,
    key: str,
    *,
    payload_key: str = 'payload',
    nested_key: str = '',
) -> bool:
    """Return whether one source explicitly carries a field."""
    return source_value(source, key, payload_key=payload_key, nested_key=nested_key) is not MISSING


def mapping_value(
    mapping: Mapping[str, object],
    key: str,
    *,
    payload_key: str = 'payload',
    nested_key: str = '',
) -> object:
    """Return one mapping field value across direct, nested, and payload scopes."""
    if key in mapping:
        return mapping.get(key, MISSING)
    if nested_key:
        nested = mapping_copy(mapping.get(nested_key))
        if key in nested:
            return nested.get(key, MISSING)
    payload = mapping_copy(mapping.get(payload_key))
    if key in payload:
        return payload.get(key, MISSING)
    if nested_key:
        payload_nested = mapping_copy(payload.get(nested_key))
        if key in payload_nested:
            return payload_nested.get(key, MISSING)
    return MISSING


def nested_mapping(
    mapping: Mapping[str, object],
    key: str,
    *,
    payload_key: str = 'payload',
) -> Dict[str, object]:
    """Return one direct mapping field or payload-nested mapping field."""
    direct = mapping_copy(mapping.get(key))
    if direct:
        return direct
    payload = mapping_copy(mapping.get(payload_key))
    return mapping_copy(payload.get(key))
