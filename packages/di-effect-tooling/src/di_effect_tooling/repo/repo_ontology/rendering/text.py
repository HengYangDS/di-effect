"""Repo ontology markdown/text rendering helpers.

Responsibility: Render compiled RepoOS mappings into markdown-safe text fragments.
Usage: Import from RepoOS markdown summary builders.
Boundary: Text formatting only; JSON row projection lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


def safe_string_from_mapping(mapping: object, key: str) -> str:
    """Return a string field from a mapping-like object."""
    value = mapping_or_empty(mapping).get(key, '')
    return str(value).strip()


def safe_number_from_mapping(mapping: object, key: str) -> object:
    """Return a numeric-like field from a mapping-like object."""
    value = mapping_or_empty(mapping).get(key, 0)
    return value if isinstance(value, (int, float)) else 0


def render_backticked_list(raw: object) -> str:
    """Render a list of string values with markdown code formatting."""
    return ', '.join(f'`{item}`' for item in _string_list(raw))


def render_path_entry(raw: object) -> str:
    """Render one path mapping entry for markdown tables."""
    if not isinstance(raw, dict):
        return 'n/a'
    path = safe_string_from_mapping(raw, 'path')
    plane = safe_string_from_mapping(raw, 'plane')
    if not path:
        return 'n/a'
    if plane:
        return f'`{path}` ({plane})'
    return f'`{path}`'


def render_projection_paths(raw: object) -> str:
    """Render one projection-path list for markdown tables."""
    if not isinstance(raw, list):
        return 'n/a'
    values = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        path = safe_string_from_mapping(item, 'path')
        plane = safe_string_from_mapping(item, 'plane')
        if not path:
            continue
        if plane:
            values.append(f'`{path}` ({plane})')
        else:
            values.append(f'`{path}`')
    return ', '.join(values) or 'n/a'


def table_cell(value: str) -> str:
    """Escape markdown table cell content."""
    return value.replace('|', '\\|')


# ============================================================================
# Private Helpers
# ============================================================================


def _string_list(raw: object) -> List[str]:
    if not isinstance(raw, list):
        return []
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if token:
            values.append(token)
    return values
