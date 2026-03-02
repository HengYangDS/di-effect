"""Repo cache path helpers.

Responsibility: Resolve cache-related paths under var/.
Usage: Call resolve_cache_dir/resolve_pycache_dir for cache paths.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_tooling.repo.layout import CACHE_DIRNAME
from di_effect_tooling.repo.layout import HYPOTHESIS_DIRNAME
from di_effect_tooling.repo.layout import PYCACHE_DIRNAME
from di_effect_tooling.repo.layout import VAR_DIRNAME
from di_effect_tooling.repo.paths.var import resolve_var_subdir
from di_effect_tooling.repo.paths.var import var_file_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'cache_file_path',
    'resolve_cache_dir',
    'resolve_hypothesis_dir',
    'resolve_pycache_dir',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_cache_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    cache_dirname: str = CACHE_DIRNAME,
) -> Path:
    """Resolve the repo cache directory.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.
        cache_dirname (str): Cache directory name override.

    Returns:
        Path: Resolved cache directory path.
    """
    return resolve_var_subdir(root, cache_dirname, var_dirname=var_dirname)


def resolve_pycache_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    cache_dirname: str = CACHE_DIRNAME,
    pycache_dirname: str = PYCACHE_DIRNAME,
) -> Path:
    """Resolve the repo pycache directory.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.
        cache_dirname (str): Cache directory name override.
        pycache_dirname (str): Pycache directory name override.

    Returns:
        Path: Resolved pycache directory path.
    """
    return (
        resolve_cache_dir(
            root,
            var_dirname=var_dirname,
            cache_dirname=cache_dirname,
        )
        / pycache_dirname
    )


def resolve_hypothesis_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    cache_dirname: str = CACHE_DIRNAME,
    hypothesis_dirname: str = HYPOTHESIS_DIRNAME,
) -> Path:
    """Resolve the repo hypothesis cache directory.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.
        cache_dirname (str): Cache directory name override.
        hypothesis_dirname (str): Hypothesis directory name override.

    Returns:
        Path: Resolved hypothesis directory path.
    """
    return (
        resolve_cache_dir(
            root,
            var_dirname=var_dirname,
            cache_dirname=cache_dirname,
        )
        / hypothesis_dirname
    )


def cache_file_path(
    filename: str,
    *,
    var_dirname: str = VAR_DIRNAME,
    cache_dirname: str = CACHE_DIRNAME,
    root: Optional[Path] = None,
) -> Path:
    """Return a cache file path (repo-relative by default).

    Args:
        filename (str): Cache filename.
        var_dirname (str): Var directory name override.
        cache_dirname (str): Cache directory name override.
        root (Optional[Path]): Repository root override.

    Returns:
        Path: Cache file path.
    """
    return var_file_path(
        filename,
        cache_dirname,
        var_dirname=var_dirname,
        root=root,
    )
