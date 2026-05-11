"""SQL identifier formatting helpers.

Responsibility: Normalize and quote SQL identifiers and select items.
Usage: Import from SQL builder modules that need consistent identifier rendering.
Boundary: No placeholder resolution, literal validation, or SQL execution.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_adapters.database.sql.syntax.identifiers import normalize_identifier
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Types and Constants
# ============================================================================

_SELECT_WILDCARD_RE = re.compile(r'^[A-Za-z_]\w*\.\*$')

# ============================================================================
# Public API
# ============================================================================


def resolve_quote(enabled: bool, quote_char: str) -> Optional[str]:
    """Resolve one optional quote character."""
    if not enabled:
        return None
    quote_char = normalize_non_empty_str(quote_char, field='quote_char')
    if len(quote_char) != 1:
        raise ValueError('quote_char must be a single character')
    return quote_char


def format_identifier(value: str, *, field: str, quote: Optional[str] = None) -> str:
    """Format one SQL identifier with optional quoting."""
    normalized = normalize_identifier(value, field=field)
    if not quote:
        return normalized
    parts = normalized.split('.')
    return '.'.join(f'{quote}{part}{quote}' for part in parts)


def format_identifiers(
    values: Sequence[str],
    *,
    field: str,
    quote: Optional[str] = None,
) -> List[str]:
    """Format one sequence of SQL identifiers."""
    if not values:
        message = f'{field} must not be empty'
        raise ValueError(message)
    return [format_identifier(value, field=field, quote=quote) for value in values]


def format_select_items(values: Sequence[str], *, quote: Optional[str]) -> List[str]:
    """Format one SELECT item sequence."""
    if not values:
        raise ValueError('column must not be empty')
    normalized: List[str] = []
    for value in values:
        if value == '*':
            normalized.append(value)
            continue
        if _SELECT_WILDCARD_RE.match(value):
            if quote:
                table = value.split('.', 1)[0]
                normalized.append(f'{quote}{table}{quote}.*')
            else:
                normalized.append(value)
            continue
        normalized.append(format_identifier(value, field='column', quote=quote))
    return normalized
