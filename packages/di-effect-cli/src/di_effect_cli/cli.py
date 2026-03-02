"""CLI convenience utilities.

Responsibility: Centralize optional rich/tqdm helpers and typer access.
Usage: Use for CLI output without hard dependencies.
Boundary: Does not register commands or run CLI apps.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Any
from typing import Iterable
from typing import cast

import typer as _typer

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'rich_print',
    'progress',
    'require_typer',
]

# ============================================================================
# Config
# ============================================================================

_RICH = optional('rich')
_TQDM = optional('tqdm')

# ============================================================================
# Public API
# ============================================================================


def _rich_print(*args: Any, **kwargs: Any) -> None:
    """Print using rich when available, falling back to typer echo.

    Args:
        *args (Any): Positional args to print.
        **kwargs (Any): Keyword args forwarded to printer.

    Notes:
        Private helper.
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
        iterable (Iterable[Any]): Items to iterate.
        **kwargs (Any): tqdm options.

    Returns:
        Iterable[Any]: Wrapped iterable (tqdm when available).

    Notes:
        Private helper.
    """
    if optional_available(_TQDM):
        tqdm = _TQDM.require('progress')
        return cast(Iterable[Any], tqdm.tqdm(iterable, **kwargs))
    return iterable


def _require_typer(_feature: str = 'cli') -> Any:
    """Return typer module.

    Args:
        _feature (str): Unused marker for parity.

    Returns:
        Any: Typer module.

    Notes:
        Private helper.
    """
    return _typer


def _echo(*args: Any, **kwargs: Any) -> None:
    """Echo to stdout/stderr without importing rich.

    Args:
        *args (Any): Positional args to print.
        **kwargs (Any): Keyword args including `sep`, `end`, `file`.

    Notes:
        Private helper.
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


# Public aliases
rich_print = _rich_print
progress = _progress
require_typer = _require_typer
