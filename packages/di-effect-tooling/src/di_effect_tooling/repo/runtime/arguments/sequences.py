"""Sequence accessors for prepared runtime argument namespaces.

Responsibility: normalize dynamic CLI namespace values into list-shaped payloads.
Usage: use these helpers when prepared command runners need repeated primitive values.
Boundary: sequence conversion only; scalar conversion lives in `arguments.access`.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path
from typing import List

from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def namespace_str_list(args: RuntimeNamespace, name: str) -> List[str]:
    """Return one namespace value as a string list."""
    value = getattr(args, name, None)
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, Iterable):
        return [str(item) for item in value]
    return [str(value)]


def namespace_path_list(args: RuntimeNamespace, name: str) -> List[Path]:
    """Return one namespace value as a path list."""
    value = getattr(args, name, None)
    if value is None:
        return []
    if isinstance(value, Path):
        return [value]
    if isinstance(value, str):
        return [Path(value)]
    if isinstance(value, Iterable):
        return [item if isinstance(item, Path) else Path(str(item)) for item in value]
    return [Path(str(value))]
