"""CLI runtime binding helpers.

Responsibility: resolve shared namespace metadata and build shared Typer bindings for CLI kernels.
Usage: import path/callable resolvers or default-backed option helpers from command/config surfaces.
Boundary: inspects namespace metadata and builds Typer declarations; does not execute resolved callables.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# Types and Constants
# ============================================================================

_MISSING = object()

# ============================================================================
# Public API
# ============================================================================


def option_from_defaults(defaults: object, name: str, help_text: str, **kwargs: object) -> object:
    """Build one Typer option from a defaults namespace attribute."""
    return typer.Option(
        getattr(defaults, name),
        '--{}'.format(name.replace('_', '-')),
        help=help_text,
        **kwargs,
    )


def toggle_from_defaults(defaults: object, name: str, flag: str, help_text: str) -> object:
    """Build one Typer boolean toggle from a defaults namespace attribute."""
    return typer.Option(
        getattr(defaults, name),
        flag,
        help=help_text,
    )


def resolve_callsite_namespace(*, namespace: Optional[object], stacklevel: int) -> object:
    """Resolve runtime namespace, defaulting to caller module globals."""
    if namespace is not None:
        return namespace
    return sys._getframe(stacklevel + 1).f_globals


def resolve_runtime_path(*, path: Optional[Path], namespace: object, role: str) -> Path:
    """Resolve one runtime path from an explicit value or shared namespace conventions."""
    if path is not None:
        return path
    resolved = _MISSING
    try:
        resolved = _resolve_namespace_value(namespace, '__file__')
    except AttributeError:
        resolved = _MISSING
    if resolved is _MISSING or not resolved:
        message = f'{role} is required when runtime namespace has no __file__'
        raise ValueError(message)
    return Path(str(resolved))


def resolve_runtime_callable(
    *,
    namespace: Optional[object],
    attr_name: Optional[str],
    fallback: Optional[Callable[..., object]],
    role: str,
) -> Callable[..., object]:
    """Resolve one callable from namespace state or a direct fallback."""
    value = fallback
    if attr_name is not None:
        if namespace is None:
            message = f'namespace is required when {role} attr lookup is configured'
            raise ValueError(message)
        resolved = _MISSING
        try:
            resolved = _resolve_namespace_value(namespace, attr_name)
        except AttributeError:
            resolved = _MISSING
        if resolved is not _MISSING:
            value = resolved
    if value is None:
        message = f'missing runtime callable for {role}'
        raise ValueError(message)
    if not callable(value):
        message = f'{role} must be callable'
        raise TypeError(message)
    return value


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_namespace_value(namespace: object, attr_name: str) -> object:
    if isinstance(namespace, MappingABC):
        namespace_mapping = cast(Mapping[str, object], namespace)
        try:
            return namespace_mapping[attr_name]
        except KeyError as exc:
            raise AttributeError(attr_name) from exc
    return getattr(namespace, attr_name)
