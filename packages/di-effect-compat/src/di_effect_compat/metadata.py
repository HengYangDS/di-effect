"""Package metadata compatibility helpers.

Responsibility: Provide distribution metadata access so tooling stays portable.
Usage: Use when reading package metadata for tooling.
Boundary: No network or installation operations.
"""

# ============================================================================
# Imports
# ============================================================================

from importlib import import_module
from inspect import signature
from typing import Any
from typing import Callable
from typing import Tuple
from typing import Type
from typing import cast

# ============================================================================
# Dependency Guard
# ============================================================================


def _load_metadata_symbols() -> Tuple[Any, Type[BaseException], Callable[..., Any]]:
    """Load metadata compatibility symbols once.

    Returns:
        Tuple[Any, Type[BaseException], Callable[..., Any]]: Loaded metadata module,
            package-not-found exception class, and entry-point loader.

    Raises:
        ImportError: If neither stdlib nor backport metadata APIs are available.
    """
    try:
        metadata_mod = import_module('importlib.metadata')
        package_not_found_error = cast(
            Type[BaseException],
            metadata_mod.PackageNotFoundError,
        )
        entry_points = cast(Callable[..., Any], metadata_mod.entry_points)
        if not signature(entry_points).parameters:
            raise ImportError('entry_points lacks parameter support')
        return metadata_mod, package_not_found_error, entry_points
    except (ImportError, AttributeError, ValueError, TypeError):
        try:
            metadata_mod = import_module('importlib_metadata')
        except ImportError as exc:
            raise ImportError('importlib-metadata is required on Python < 3.10') from exc
        package_not_found_error = cast(
            Type[BaseException],
            metadata_mod.PackageNotFoundError,
        )
        entry_points = cast(Callable[..., Any], metadata_mod.entry_points)
        return metadata_mod, package_not_found_error, entry_points


metadata, PackageNotFoundError, entry_points = _load_metadata_symbols()

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'metadata',
    'entry_points',
    'PackageNotFoundError',
]
