"""Path helpers for stdlib.

Responsibility: Normalize and format filesystem paths consistently.
Usage: Use normalize_path/format_path for path arguments in scripts and tools.
Boundary: No filesystem mutation or I/O.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path

# ============================================================================
# Public API
# ============================================================================


def normalize_path(path: Path, base: Path) -> Path:
    """Return absolute path under base when relative."""
    expanded = path.expanduser()
    if expanded.is_absolute():
        return expanded
    return base / expanded


def safe_resolve(path: Path) -> Path:
    """Resolve one path without failing on filesystem errors."""
    try:
        return path.resolve()
    except OSError:
        return path


def stable_paths(paths: Iterable[Path], *, resolve: bool = True) -> list[Path]:
    """Return unique paths in stable POSIX order."""
    unique = {safe_resolve(path) if resolve else path for path in paths}
    return sorted(unique, key=lambda path: path.as_posix())


def existing_files(paths: Iterable[Path]) -> tuple[Path, ...]:
    """Return unique existing files in stable POSIX order."""
    return tuple(path for path in stable_paths(paths) if path.is_file())


def relative_path(
    path: Path,
    root: Path,
    *,
    resolve: bool = False,
    fallback_unresolved: bool = False,
) -> str | None:
    """Return path relative to root when possible."""
    candidate = safe_resolve(path) if resolve else path
    base = safe_resolve(root) if resolve else root
    try:
        return candidate.relative_to(base).as_posix()
    except ValueError:
        if resolve and fallback_unresolved:
            try:
                return path.relative_to(root).as_posix()
            except ValueError:
                return None
        return None


def format_path(
    path: Path,
    root: Path,
    *,
    resolve: bool = False,
    fallback_unresolved: bool = False,
) -> str:
    """Return path relative to root when possible."""
    relative = relative_path(
        path,
        root,
        resolve=resolve,
        fallback_unresolved=fallback_unresolved,
    )
    if relative is not None:
        return relative
    if resolve and not fallback_unresolved:
        return safe_resolve(path).as_posix()
    return path.as_posix()
