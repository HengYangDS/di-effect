"""Repo var path helpers.

Responsibility: Resolve var/ directory paths within a repo.
Usage: Call resolve_var_dir/resolve_var_subdir for var paths.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_tooling.repo.layout import VAR_DIRNAME
from di_effect_tooling.repo.paths._shared import _normalize_subdir

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_var_dir',
    'resolve_var_subdir',
    'var_file_path',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_var_dir(root: Path, *, var_dirname: str = VAR_DIRNAME) -> Path:
    """Resolve the repo var directory.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.

    Returns:
        Path: Resolved var directory path.
    """
    return root / var_dirname


def resolve_var_subdir(
    root: Path,
    name: str,
    *,
    var_dirname: str = VAR_DIRNAME,
) -> Path:
    """Resolve a subdirectory under var/.

    Args:
        root (Path): Repository root.
        name (str): Var subdirectory name.
        var_dirname (str): Var directory name override.

    Returns:
        Path: Resolved var subdirectory path.
    """
    return resolve_var_dir(root, var_dirname=var_dirname) / _normalize_subdir(name)


def var_file_path(
    filename: str,
    subdir: str,
    *,
    var_dirname: str = VAR_DIRNAME,
    root: Optional[Path] = None,
) -> Path:
    """Return a var/ subdir file path (repo-relative by default).

    Args:
        filename (str): Filename to append.
        subdir (str): Var subdirectory name.
        var_dirname (str): Var directory name override.
        root (Optional[Path]): Repository root override.

    Returns:
        Path: Resolved file path.
    """
    if root is None:
        base = Path(var_dirname) / _normalize_subdir(subdir)
    else:
        base = resolve_var_subdir(root, subdir, var_dirname=var_dirname)
    return base / filename
