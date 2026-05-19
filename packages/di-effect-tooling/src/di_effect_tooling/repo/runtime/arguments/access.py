"""Scalar accessors for prepared runtime argument namespaces.

Responsibility: normalize dynamic CLI namespace values at command-boundary call sites.
Usage: use these helpers when prepared command runners need concrete primitive values.
Boundary: value conversion only; no CLI parsing, config loading, or filesystem resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Public API
# ============================================================================


def namespace_bool(args: object, name: str, default: bool = False) -> bool:
    """Return one namespace value as a boolean."""
    return bool(getattr(args, name, default))


def namespace_optional_bool(args: object, name: str) -> bool | None:
    """Return one namespace value as an optional boolean."""
    value = getattr(args, name, None)
    if value is None or isinstance(value, bool):
        return value
    return bool(value)


def namespace_path(args: object, name: str, default: object = '') -> Path:
    """Return one namespace value as a path."""
    return Path(str(getattr(args, name, default) or default))


def namespace_str(args: object, name: str, default: str = '') -> str:
    """Return one namespace value as a string."""
    return str(getattr(args, name, default) or default)


def namespace_optional_str(args: object, name: str) -> str | None:
    """Return one namespace value as a non-empty optional string."""
    token = namespace_str(args, name).strip()
    return token or None


def namespace_int(args: object, name: str, default: int = 0) -> int:
    """Return one namespace value as an integer."""
    value = getattr(args, name, None)
    if value is None:
        return default
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    token = str(value).strip()
    return int(token) if token else default


def namespace_optional_float(args: object, name: str) -> float | None:
    """Return one namespace value as an optional float."""
    value = getattr(args, name, None)
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    token = str(value).strip()
    return float(token) if token else None
