"""CLI helpers with optional rich/typer/tqdm support."""

import builtins
from typing import Any
from typing import Iterable
from typing import Optional

from di_effect_core.optional import optional
from di_effect_core.optional import optional_available

RICH = optional('rich')
TQDM = optional('tqdm')
TYPER = optional('typer')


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


def require_typer(feature: str = 'cli') -> Optional[Any]:
    """Return typer module or raise when missing."""
    return TYPER.require(feature)
