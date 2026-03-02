"""Repository bootstrap helpers.

Responsibility: Configure sys.path, pycache, and warnings for repo scripts.
Usage: Call bootstrap_script(...) before running repo utilities.
Boundary: No external command execution; only local cache setup.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
import warnings
from pathlib import Path
from typing import Optional

from di_effect_tooling.python.runtime import is_python_at_least
from di_effect_tooling.repo.layout import PACKAGES_DIRNAME
from di_effect_tooling.repo.layout_spec import RepoLayout
from di_effect_tooling.repo.paths.cache import resolve_pycache_dir
from di_effect_tooling.repo.root import resolve_repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'bootstrap_repo_paths',
    'bootstrap_script',
    'configure_pycache_prefix',
    'configure_warning_filters',
]

# ============================================================================
# Public API
# ============================================================================


def configure_pycache_prefix(
    script_root: Path,
    *,
    layout: Optional[RepoLayout] = None,
) -> None:
    """Configure the pycache prefix for repo scripts.

    Args:
        script_root (Path): Repository root for pycache storage.
        layout (Optional[RepoLayout]): Optional layout overrides.
    """
    sys.dont_write_bytecode = True
    if layout is None:
        pycache_root = resolve_pycache_dir(script_root)
    else:
        pycache_root = resolve_pycache_dir(
            script_root,
            var_dirname=layout.var_dirname,
            cache_dirname=layout.cache_dirname,
            pycache_dirname=layout.pycache_dirname,
        )
    if hasattr(sys, 'pycache_prefix') and not is_python_at_least(3, 14):
        if sys.pycache_prefix:
            os.environ.setdefault('PYTHONPYCACHEPREFIX', sys.pycache_prefix)
            sys.dont_write_bytecode = False
            return
        try:
            pycache_root.mkdir(parents=True, exist_ok=True)
        except OSError:
            return
        os.environ.setdefault('PYTHONPYCACHEPREFIX', str(pycache_root))
        try:
            sys.pycache_prefix = str(pycache_root)
        except (AttributeError, TypeError, ValueError):
            return
        sys.dont_write_bytecode = False


def configure_warning_filters() -> None:
    """Configure warning filters for newer Python versions."""
    if not is_python_at_least(3, 14):
        return
    warnings.filterwarnings(
        'ignore',
        category=SyntaxWarning,
    )


def bootstrap_script(script_path: Path, *, include_packages: bool = True) -> Path:
    """Return script root after configuring sys.path, pycache, and packages.

    Args:
        script_path (Path): Path to the calling script.
        include_packages (bool): Whether to add package src paths.

    Returns:
        Path: Resolved repository root.
    """
    script_root = resolve_repo_root(script_path)
    root_value = str(script_root)
    if root_value not in sys.path:
        sys.path.insert(0, root_value)
    configure_warning_filters()
    configure_pycache_prefix(script_root)
    if include_packages:
        _add_package_paths(script_root)
    return script_root


def bootstrap_repo_paths(script_path: Path, *, include_packages: bool = True) -> Path:
    """Bootstrap repo root and optional package paths.

    Args:
        script_path (Path): Path to the calling script.
        include_packages (bool): Whether to add package src paths.

    Returns:
        Path: Resolved repository root.
    """
    return bootstrap_script(script_path, include_packages=include_packages)


# ============================================================================
# Private Helpers
# ============================================================================


def _add_package_paths(repo_root: Path) -> None:
    """Add package src paths to sys.path when available.

    Args:
        repo_root (Path): Repo root path.

    Notes:
        Private helper.
    """
    packages_dir = repo_root / PACKAGES_DIRNAME
    if not packages_dir.is_dir():
        return
    for entry in sorted(packages_dir.iterdir()):
        src = entry / 'src'
        if not src.is_dir():
            continue
        src_value = str(src)
        if src_value not in sys.path:
            sys.path.insert(0, src_value)
