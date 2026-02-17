"""CLI helpers with optional rich/tqdm support."""

# ============================================================================
# Imports
# ============================================================================

import builtins
from typing import Any
from typing import Iterable

import typer as _typer

from di_effect_core.optional import optional
from di_effect_core.optional import optional_available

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
