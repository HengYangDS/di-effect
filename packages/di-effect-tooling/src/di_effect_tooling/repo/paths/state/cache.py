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

from di_effect_tooling.repo.layout.dirnames import CACHE_DIRNAME
from di_effect_tooling.repo.layout.dirnames import HYPOTHESIS_DIRNAME
from di_effect_tooling.repo.layout.dirnames import PYCACHE_DIRNAME
from di_effect_tooling.repo.layout.dirnames import VAR_DIRNAME
from di_effect_tooling.repo.paths.state.var import resolve_nested_state_dir
from di_effect_tooling.repo.paths.state.var import resolve_state_dir
from di_effect_tooling.repo.paths.state.var import var_file_path

# ============================================================================
# Public API
# ============================================================================


def resolve_cache_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    cache_dirname: str = CACHE_DIRNAME,
) -> Path:
    """Resolve the repo cache directory."""
    return resolve_state_dir(root, cache_dirname, var_dirname=var_dirname)


def resolve_pycache_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    cache_dirname: str = CACHE_DIRNAME,
    pycache_dirname: str = PYCACHE_DIRNAME,
) -> Path:
    """Resolve the repo pycache directory."""
    return resolve_nested_state_dir(
        root,
        cache_dirname,
        pycache_dirname,
        var_dirname=var_dirname,
    )


def resolve_hypothesis_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    cache_dirname: str = CACHE_DIRNAME,
    hypothesis_dirname: str = HYPOTHESIS_DIRNAME,
) -> Path:
    """Resolve the repo hypothesis cache directory."""
    return resolve_nested_state_dir(
        root,
        cache_dirname,
        hypothesis_dirname,
        var_dirname=var_dirname,
    )


def cache_file_path(
    filename: str,
    *,
    var_dirname: str = VAR_DIRNAME,
    cache_dirname: str = CACHE_DIRNAME,
    root: Optional[Path] = None,
) -> Path:
    """Return a cache file path (repo-relative by default)."""
    return var_file_path(
        filename,
        cache_dirname,
        var_dirname=var_dirname,
        root=root,
    )
