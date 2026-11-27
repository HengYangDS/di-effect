"""CLI convenience utilities (rich/tqdm helpers).

Responsibility: Centralize optional rich/tqdm helpers with a plain stream fallback.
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

# ============================================================================
# Types and Constants
# ============================================================================

_RICH = presentation_optional_dependency(DEPENDENCY_RICH)
_TQDM = presentation_optional_dependency(DEPENDENCY_TQDM)

# ============================================================================
# Public API
# ============================================================================


def rich_print(*args: object, **kwargs: object) -> None:
    """Print using rich when available, falling back to a plain stream write."""
    _rich_print_with(_RICH, *args, **kwargs)


def progress(iterable: Iterable[object], **kwargs: object) -> Iterable[object]:
    """Wrap an iterable with tqdm when available."""
    return _progress_with(_TQDM, iterable, **kwargs)


# ============================================================================
# Private Helpers
# ============================================================================


def _echo(*args: object, **kwargs: object) -> None:
    """Write to stdout, or to the given file, without importing rich."""
    sep = str(kwargs.pop("sep", " "))
    end = str(kwargs.pop("end", "\n"))
    file = kwargs.pop("file", None)
    write = getattr(sys.stdout if file is None else file, "write", None)
    if callable(write):
        write(sep.join(str(arg) for arg in args) + end)


def _progress_with(
    tqdm_optional: OptionalDependency,
    iterable: Iterable[object],
    **kwargs: object,
) -> Iterable[object]:
    """Apply the shared tqdm-backed progress implementation."""
    if optional_available(tqdm_optional):
        tqdm = tqdm_optional.require("progress")
        return cast("Iterable[object]", tqdm.tqdm(iterable, **kwargs))
    return iterable


def _rich_print_with(
    rich_optional: OptionalDependency,
    *args: object,
    **kwargs: object,
) -> None:
    """Apply the shared rich-backed print implementation."""
    if optional_available(rich_optional):
        rich = rich_optional.require("rich_print")
        printer = getattr(rich, "print", None)
        if callable(printer):
            printer(*args, **kwargs)
            return
    _echo(*args, **kwargs)
