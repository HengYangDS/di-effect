"""CLI convenience utilities.

Responsibility: Centralize optional rich/tqdm helpers and typer access.
Usage: Use for CLI output without hard dependencies.
Boundary: Does not register commands or run CLI apps.
"""

# ============================================================================
# Imports
# ============================================================================

import builtins
from typing import Any
from typing import Iterable

import typer as _typer

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available

# ============================================================================
# Dependency Guard
# ============================================================================

_RICH = optional('rich')
_TQDM = optional('tqdm')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'rich_print',
    'progress',
    'require_typer',
]

# ============================================================================
# Public API
# ============================================================================


def rich_print(*args: Any, **kwargs: Any) -> None:
    """Print using rich when available, falling back to builtins.print."""
    if optional_available(_RICH):
        rich = _RICH.require('rich_print')
        rich.print(*args, **kwargs)
        return
    builtins.print(*args, **kwargs)


def progress(iterable: Iterable[Any], **kwargs: Any) -> Iterable[Any]:
    """Wrap an iterable with tqdm when available."""
    if optional_available(_TQDM):
        tqdm = _TQDM.require('progress')
        return tqdm.tqdm(iterable, **kwargs)
    return iterable


def require_typer(_feature: str = 'cli') -> Any:
    """Return typer module."""
    return _typer
