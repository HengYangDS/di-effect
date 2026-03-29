"""Private parsing helpers for lint gate policy modules.

Responsibility: normalize and validate raw lint gate policy values.
Usage: imported by sibling lint gate policy modules only.
Boundary: pure parsing helpers; no policy file IO or module state mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_prefix(value: str) -> str:
    return value.replace('\\', '/').strip()


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else _normalize_prefix(item)
        if token:
            values.append(token)
    return tuple(values)


def _as_bool(raw: object) -> bool:
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        token = raw.strip().lower()
        if token in {'1', 'true', 'yes', 'y', 'on'}:
            return True
        if token in {'0', 'false', 'no', 'n', 'off'}:
            return False
    raise TypeError(f'Expected bool-like value, got {raw!r}')


def _as_int(raw: object, *, minimum: int = 1) -> int:
    if isinstance(raw, int):
        value = raw
    elif isinstance(raw, str):
        value = int(raw.strip())
    else:
        raise TypeError(f'Expected int-like value, got {type(raw).__name__}')
    if value < minimum:
        raise ValueError(f'Expected int >= {minimum}, got {value}')
    return value


def _as_extensions(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    items = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip().lower()
        if not token:
            continue
        if not token.startswith('.'):
            token = '.' + token
        items.append(token)
    return tuple(items)


def _as_modes(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        mode = item.strip().lower()
        if mode:
            values.append(mode)
    return tuple(values)


def _as_rel_path(raw: object, *, field: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    return normalize_rel_path(raw)
