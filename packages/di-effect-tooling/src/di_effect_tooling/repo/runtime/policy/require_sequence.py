"""Policy loader sequence field coercion helpers.

Responsibility: coerce required TOML list values into normalized tuple and path forms.
Usage: import directly from policy parsers that need sequence coercion.
Boundary: sequence validation only; scalar validation lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from .paths import normalize_rel_path
from .require_scalar import require_string

# ============================================================================
# Public API
# ============================================================================


def require_string_tuple(
    raw: object,
    *,
    field: Optional[str] = None,
    label: Optional[str] = None,
    normalize_paths: bool = False,
    lower: bool = False,
    dedupe: bool = False,
) -> Tuple[str, ...]:
    """Return one normalized tuple of strings from a TOML list field."""
    field_name = _field_name(field=field, label=label)
    strict_items = label is not None and field is None
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field_name} list, got {type(raw).__name__}')
    values = []
    seen = set()
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {field_name} list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if lower:
            token = token.lower()
        if not token:
            if strict_items:
                raise ValueError(f'{field_name} must be non-empty')
            continue
        if dedupe and token in seen:
            continue
        seen.add(token)
        values.append(token)
    return tuple(values)


def require_rel_path(
    raw: object, *, field: Optional[str] = None, label: Optional[str] = None
) -> Path:
    """Return one required repo-relative path field."""
    field_name = _field_name(field=field, label=label)
    token = require_string(raw, field=field_name, normalize_path=True).strip('/')
    if not token:
        raise ValueError(f'{field_name} must be non-empty')
    return Path(token)


def require_rel_path_tuple(
    raw: object,
    *,
    field: Optional[str] = None,
    label: Optional[str] = None,
) -> Tuple[Path, ...]:
    """Return one tuple of required repo-relative path fields."""
    field_name = _field_name(field=field, label=label)
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field_name} list, got {type(raw).__name__}')
    return tuple(require_rel_path(item, field=field_name) for item in raw)


def require_guidance_hint(
    raw: object,
    *,
    field: Optional[str] = None,
    label: Optional[str] = None,
) -> str:
    """Return a semicolon-joined guidance hint from one string list field."""
    return '; '.join(require_string_tuple(raw, field=field, label=label))


# ============================================================================
# Private Helpers
# ============================================================================


def _field_name(*, field: Optional[str], label: Optional[str]) -> str:
    value = str(field or label or '').strip()
    if not value:
        raise ValueError('field must be non-empty')
    return value
