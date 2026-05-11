"""Canonical metadata normalization helpers.

Responsibility: normalize package metadata fields into stable comparison shapes.
Usage: import from sibling canonical metadata modules only.
Boundary: normalization only; loading and mismatch reporting live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Public API
# ============================================================================


def normalize_license(value: object) -> object:
    """Normalize license metadata for comparison."""
    return value


def normalize_readme(value: object) -> Optional[Tuple[str, Optional[str], Optional[str]]]:
    """Normalize readme metadata for comparison."""
    if value is None:
        return None
    if isinstance(value, str):
        return ('file', value, None)
    if isinstance(value, MappingABC):
        value_mapping = mapping_or_empty(value)
        file_value = value_mapping.get('file')
        text_value = value_mapping.get('text')
        content_type = value_mapping.get('content-type')
        if file_value and not text_value:
            return ('file', str(file_value), _optional_string(content_type))
        return ('text', _optional_string(text_value), _optional_string(content_type))
    return ('other', str(value), None)


def normalize_authors(value: object) -> Tuple[Tuple[str, str], ...]:
    """Normalize authors metadata for comparison."""
    if not value:
        return ()
    if not isinstance(value, list):
        return ((str(value), ''),)
    entries: List[Tuple[str, str]] = []
    for entry in value:
        if isinstance(entry, MappingABC):
            entry_mapping = mapping_or_empty(entry)
            name = entry_mapping.get('name') or ''
            email = entry_mapping.get('email') or ''
            entries.append((str(name), str(email)))
        else:
            entries.append((str(entry), ''))
    return tuple(sorted(entries))


def normalize_build_system(value: object) -> Tuple[Tuple[str, ...], Optional[str]]:
    """Normalize build-system metadata for comparison."""
    if not isinstance(value, MappingABC):
        return (), None
    value_mapping = mapping_or_empty(value)
    requires = value_mapping.get('requires')
    backend = value_mapping.get('build-backend')
    requires_list = string_sequence(requires)
    return tuple(requires_list), str(backend) if backend is not None else None


# ============================================================================
# Private Helpers
# ============================================================================


def _optional_string(value: object) -> Optional[str]:
    if value is None:
        return None
    return str(value)
