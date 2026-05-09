"""Placeholder helpers for SQL clause and statement builders.

Responsibility: Normalize placeholder styles shared by SQL builder modules.
Usage: Import when a builder needs positional or named placeholder sequences.
Boundary: No SQL execution, identifier validation, or statement assembly.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Sequence

from di_effect_adapters.database.sql.syntax.formatting import format_identifiers
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Types and Constants
# ============================================================================

_PLACEHOLDER_STYLES = {'qmark': '?', 'format': '%s', 'named': None}

# ============================================================================
# Public API
# ============================================================================


def repeat_placeholder(token: str, count: int) -> str:
    """Repeat one placeholder token."""
    token = normalize_non_empty_str(token, field='placeholder')
    if count <= 0:
        raise ValueError('placeholder count must be positive')
    return ', '.join([token] * count)


def resolve_placeholders(count: int, style: str, columns: Optional[Sequence[str]]) -> str:
    """Resolve one placeholder list for INSERT/REPLACE statements."""
    if count <= 0:
        raise ValueError('placeholder count must be positive')
    if style == 'named':
        if not columns:
            raise ValueError('named placeholders require columns')
        normalized = format_identifiers(columns, field='column')
        return ', '.join(f':{value}' for value in normalized)
    token = _PLACEHOLDER_STYLES.get(style)
    if token is None:
        raise ValueError('placeholder_style must be qmark, format, or named')
    return repeat_placeholder(token, count)
