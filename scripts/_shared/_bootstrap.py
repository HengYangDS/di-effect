"""Bootstrap helpers for repo scripts."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
import warnings
from pathlib import Path

# ============================================================================
# Public API
# ============================================================================


def configure_pycache_prefix(script_root: Path) -> None:
    sys.dont_write_bytecode = True
    pycache_root = script_root / 'var' / 'cache' / 'pycache'
    if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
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
    if sys.version_info < (3, 14):
        return
    warnings.filterwarnings(
        'ignore',
        category=SyntaxWarning,
    )


def bootstrap_script(script_path: Path, *, include_packages: bool = True) -> Path:
    """Return script root after configuring sys.path, pycache, and packages."""
    script_root = _resolve_repo_root(script_path)
    root_value = str(script_root)
    if root_value not in sys.path:
        sys.path.insert(0, root_value)
    configure_warning_filters()
    configure_pycache_prefix(script_root)
    if include_packages:
        _add_package_paths(script_root)
    return script_root


def bootstrap_repo_paths(script_path: Path, *, include_packages: bool = True) -> Path:
    """Bootstrap repo root and optional packages paths."""
    return bootstrap_script(script_path, include_packages=include_packages)


# ============================================================================
# Helpers
# ============================================================================


def _resolve_repo_root(script_path: Path) -> Path:
    """Resolve repo root based on pyproject or VCS markers."""
    candidate = script_path.resolve()
    if candidate.is_file():
        candidate = candidate.parent
    for parent in (candidate, *candidate.parents):
        if (parent / 'pyproject.toml').is_file():
            return parent
        if (parent / '.git').exists():
            return parent
    return candidate


def _add_package_paths(repo_root: Path) -> None:
    """Add package src paths to sys.path when available."""
    packages_dir = repo_root / 'packages'
    if not packages_dir.is_dir():
        return
    for entry in sorted(packages_dir.iterdir()):
        src = entry / 'src'
        if not src.is_dir():
            continue
        src_value = str(src)
        if src_value not in sys.path:
            sys.path.insert(0, src_value)
