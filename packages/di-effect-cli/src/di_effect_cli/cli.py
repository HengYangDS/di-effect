"""CLI helpers with optional rich/tqdm support."""

import builtins
from typing import Any
from typing import Iterable

from di_effect_core.exceptions import DependencyError
from di_effect_core.optional import optional
from di_effect_core.optional import optional_available

try:
    import typer as _typer
except ImportError:
    _typer = None

RICH = optional('rich')
TQDM = optional('tqdm')


def rich_print(*args: Any, **kwargs: Any) -> None:
    """Print using rich when available, falling back to builtins.print."""
    if optional_available(RICH):
        rich = RICH.require('rich_print')
        rich.print(*args, **kwargs)
        return
    builtins.print(*args, **kwargs)


def progress(iterable: Iterable[Any], **kwargs: Any) -> Iterable[Any]:
    """Wrap an iterable with tqdm when available."""
    if optional_available(TQDM):
        tqdm = TQDM.require('progress')
        return tqdm.tqdm(iterable, **kwargs)
    return iterable


def require_typer(feature: str = 'cli') -> Any:
    """Return typer module or raise when missing."""
    if _typer is None:
        raise DependencyError(f'typer is required for {feature}')
    return _typer
