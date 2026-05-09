"""Policy loader scalar field coercion helpers.

Responsibility: coerce required TOML scalar values into normalized typed values.
Usage: import directly from policy parsers that need scalar coercion.
Boundary: scalar validation only; sequence and path-list validation live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Optional
from typing import Pattern

from .paths import normalize_rel_path

# ============================================================================
# Public API
# ============================================================================


def require_string(raw: object, *, field: str, normalize_path: bool = False) -> str:
    """Return one required non-empty string field."""
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    token = normalize_rel_path(raw) if normalize_path else raw.strip()
    if not token:
        raise ValueError(f'{field} must be non-empty')
    return token


def require_int(raw: object, *, field: str, minimum: Optional[int] = None) -> int:
    """Return one required integer-like field."""
    if isinstance(raw, bool):
        raise TypeError(f'Expected {field} int-like value, got bool')
    if isinstance(raw, int):
        value = raw
    elif isinstance(raw, str):
        try:
            value = int(raw.strip())
        except ValueError:
            raise ValueError(f'Expected {field} int-like value, got {raw!r}') from None
    else:
        raise TypeError(f'Expected {field} int-like value, got {type(raw).__name__}')
    if minimum is not None and value < minimum:
        raise ValueError(f'{field} must be >= {minimum}')
    return value


def require_float(
    raw: object,
    *,
    field: str,
    minimum: Optional[float] = None,
    maximum: Optional[float] = None,
) -> float:
    """Return one required float-like field."""
    if isinstance(raw, (int, float)):
        value = float(raw)
    elif isinstance(raw, str):
        try:
            value = float(raw.strip())
        except ValueError:
            raise ValueError(f'Expected {field} float-like value, got {raw!r}') from None
    else:
        raise TypeError(f'Expected {field} float-like value, got {type(raw).__name__}')
    if minimum is not None and value < minimum:
        raise ValueError(f'{field} must be >= {minimum}')
    if maximum is not None and value > maximum:
        raise ValueError(f'{field} must be <= {maximum}')
    return value


def require_bool(raw: object, *, field: Optional[str] = None, label: Optional[str] = None) -> bool:
    """Return one required boolean field."""
    field_name = _field_name(field=field, label=label)
    if not isinstance(raw, bool):
        raise TypeError(f'Expected {field_name} bool, got {type(raw).__name__}')
    return raw


def require_bool_like(raw: object, *, field: str = 'value') -> bool:
    """Return one required boolean or string boolean field."""
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        token = raw.strip().lower()
        if token in {'1', 'true', 'yes', 'y', 'on'}:
            return True
        if token in {'0', 'false', 'no', 'n', 'off'}:
            return False
    label = 'bool-like value' if field == 'value' else f'{field} bool-like value'
    raise TypeError(f'Expected {label}, got {raw!r}')


def require_pattern(raw: object, *, field: str, flags: int = 0) -> Pattern[str]:
    """Return one required compiled regex pattern field."""
    pattern = require_string(raw, field=field)
    return re.compile(pattern, flags)


# ============================================================================
# Private Helpers
# ============================================================================


def _field_name(*, field: Optional[str], label: Optional[str]) -> str:
    value = str(field or label or '').strip()
    if not value:
        raise ValueError('field must be non-empty')
    return value
