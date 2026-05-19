"""CLI convenience utilities (rich/tqdm/typer helpers).

Responsibility: Centralize optional rich/tqdm helpers and typer access.
Usage: Import for CLI output without hard dependencies.
Boundary: Pure helpers; no CLI registration or side effects.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Iterable
from typing import cast

from di_effect_cli.presentation.dependencies import presentation_optional_dependency
from di_effect_cli.presentation.registry import DEPENDENCY_RICH
from di_effect_cli.presentation.registry import DEPENDENCY_TQDM
from di_effect_core.optional.core import OptionalDependency
from di_effect_core.optional.core import optional_available
from di_effect_foundation.typing.dynamic import DynamicValue
from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# Types and Constants
# ============================================================================

_RICH = presentation_optional_dependency(DEPENDENCY_RICH)
_TQDM = presentation_optional_dependency(DEPENDENCY_TQDM)

# ============================================================================
# Public API
# ============================================================================


def rich_print(*args: object, **kwargs: object) -> None:
    """Print using rich when available, falling back to typer echo."""
    _rich_print_with(_RICH, typer, *args, **kwargs)


def progress(iterable: Iterable[object], **kwargs: object) -> Iterable[object]:
    """Wrap an iterable with tqdm when available."""
    return _progress_with(_TQDM, iterable, **kwargs)


def require_typer(_feature: str = 'cli') -> DynamicValue:
    """Return typer module."""
    return typer


# ============================================================================
# Private Helpers
# ============================================================================


def _echo(*args: object, **kwargs: object) -> None:
    """Echo to stdout/stderr without importing rich."""
    _echo_with_typer(typer, *args, **kwargs)


def _echo_with_typer(typer_module: DynamicValue, *args: object, **kwargs: object) -> None:
    """Echo to stdout/stderr without importing rich."""
    sep = str(kwargs.pop('sep', ' '))
    end = str(kwargs.pop('end', '\n'))
    file = kwargs.pop('file', None)
    kwargs.pop('flush', None)
    message = sep.join(str(arg) for arg in args) + end
    if file is None:
        typer_module.echo(message, nl=False, **kwargs)
        return
    if file is sys.stderr:
        typer_module.echo(message, nl=False, err=True, **kwargs)
        return
    write = getattr(file, 'write', None)
    if callable(write):
        write(message)


def _progress_with(
    tqdm_optional: OptionalDependency,
    iterable: Iterable[object],
    **kwargs: object,
) -> Iterable[object]:
    """Apply the shared tqdm-backed progress implementation."""
    if optional_available(tqdm_optional):
        tqdm = tqdm_optional.require('progress')
        return cast(Iterable[object], tqdm.tqdm(iterable, **kwargs))
    return iterable


def _rich_print_with(
    rich_optional: OptionalDependency,
    typer_module: DynamicValue,
    *args: object,
    **kwargs: object,
) -> None:
    """Apply the shared rich-backed print implementation."""
    if optional_available(rich_optional):
        rich = rich_optional.require('rich_print')
        printer = getattr(rich, 'print', None)
        if callable(printer):
            printer(*args, **kwargs)
            return
    _echo_with_typer(typer_module, *args, **kwargs)
