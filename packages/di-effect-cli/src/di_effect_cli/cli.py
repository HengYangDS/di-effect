"""Backward-compatible CLI helper module.

Responsibility: Preserve legacy ``di_effect_cli.cli`` import behavior.
Usage: Import helper functions and monkeypatch module internals in tests/callers.
Boundary: Helper utilities only; no CLI registration.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Any
from typing import Iterable
from typing import cast

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_tooling.cli.runtime import typer as _typer

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'rich_print',
    'progress',
    'require_typer',
]

# ============================================================================
# Types and Constants
# ============================================================================

_RICH = optional('rich')
_TQDM = optional('tqdm')

# ============================================================================
# Public API
# ============================================================================

rich_print = cast(Any, None)
progress = cast(Any, None)
require_typer = cast(Any, None)

# ============================================================================
# Helpers
# ============================================================================


def _rich_print(*args: Any, **kwargs: Any) -> None:
    """Print using rich when available, falling back to typer echo.

    Args:
        *args (Any): Positional values to print.
        **kwargs (Any): Keyword options forwarded to printer/echo.
    """
    if optional_available(_RICH):
        rich = _RICH.require('rich_print')
        printer = getattr(rich, 'print', None)
        if callable(printer):
            printer(*args, **kwargs)
            return
    _echo(*args, **kwargs)


def _progress(iterable: Iterable[Any], **kwargs: Any) -> Iterable[Any]:
    """Wrap an iterable with tqdm when available.

    Args:
        iterable (Iterable[Any]): Source iterable.
        **kwargs (Any): tqdm keyword options.

    Returns:
        Iterable[Any]: Wrapped iterable when tqdm is available, otherwise input iterable.
    """
    if optional_available(_TQDM):
        tqdm = _TQDM.require('progress')
        return cast(Iterable[Any], tqdm.tqdm(iterable, **kwargs))
    return iterable


def _require_typer(_feature: str = 'cli') -> Any:
    """Return the typer module for compatibility.

    Args:
        _feature (str): Compatibility parameter retained for legacy callers.

    Returns:
        Any: Imported typer module.
    """
    return _typer


def _echo(*args: Any, **kwargs: Any) -> None:
    """Echo to stdout/stderr without importing rich.

    Args:
        *args (Any): Positional values to print.
        **kwargs (Any): Echo options such as ``sep``, ``end``, and ``file``.
    """
    sep = kwargs.pop('sep', ' ')
    end = kwargs.pop('end', '\n')
    file = kwargs.pop('file', None)
    kwargs.pop('flush', None)
    message = sep.join(str(arg) for arg in args) + end
    if file is None:
        _typer.echo(message, nl=False, **kwargs)
        return
    if file is sys.stderr:
        _typer.echo(message, nl=False, err=True, **kwargs)
        return
    file.write(message)


# ============================================================================
# Module State
# ============================================================================

rich_print = _rich_print
progress = _progress
require_typer = _require_typer
