"""Transition source payload access helpers.

Responsibility: read transition fields from direct, nested, and payload-backed sources.
Usage: import from transition contract or capsule normalizers before field-specific coercion.
Boundary: source-shape access only; no contract, capsule, policy, or IO semantics.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping

from di_effect_contracts.repo.payloads.access import MISSING as PAYLOAD_MISSING
from di_effect_contracts.repo.payloads.access import mapping_value as payload_mapping_value
from di_effect_contracts.repo.payloads.access import source_field_present as payload_field_present
from di_effect_contracts.repo.payloads.access import source_mapping as payload_source_mapping
from di_effect_contracts.repo.payloads.access import source_value as payload_source_value

# ============================================================================
# Types and Constants
# ============================================================================

MISSING = PAYLOAD_MISSING

# ============================================================================
# Public API
# ============================================================================


def source_value(source: object, key: str, *, nested_key: str) -> object:
    """Return one transition source field value or ``MISSING``."""
    return payload_source_value(source, key, nested_key=nested_key)


def source_field_present(source: object, key: str, *, nested_key: str) -> bool:
    """Return whether one transition source explicitly carries a field."""
    return payload_field_present(source, key, nested_key=nested_key)


def source_mapping(source: object, key: str) -> Dict[str, object]:
    """Return one nested mapping from direct source fields or payload fields."""
    return payload_source_mapping(source, key)


def explicit_nested_mapping(source: object, nested_key: str) -> Dict[str, object]:
    """Return an explicit transition container from a source or its payload."""
    return source_mapping(source, nested_key)


def mapping_value(
    mapping: Mapping[str, object],
    key: str,
    *,
    nested_key: str,
) -> object:
    """Return one mapping field value across direct, nested, and payload scopes."""
    return payload_mapping_value(mapping, key, nested_key=nested_key)
