"""Python path helpers for repo tooling.

Responsibility: Build and apply repo PYTHONPATH and runtime env defaults.
Usage: Call build_pythonpath/apply_pythonpath in script entrypoints.
Boundary: Creates cache directories but does not execute external commands.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from contextlib import suppress
from pathlib import Path
from typing import Dict
from typing import Optional

from di_effect_tooling.python.runtime import is_python_at_least
from di_effect_tooling.repo.bootstrap import configure_pycache_prefix
from di_effect_tooling.repo.layout_spec import RepoLayout
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.paths.cache import resolve_hypothesis_dir
from di_effect_tooling.repo.paths.cache import resolve_pycache_dir
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'apply_pythonpath',
    'apply_sys_path',
    'build_pythonpath',
]

# ============================================================================
# Public API
# ============================================================================


def build_pythonpath(root: Optional[Path] = None, include_root: bool = True) -> str:
    """Build the PYTHONPATH string for the repo.

    Args:
        root (Optional[Path]): Repository root override.
        include_root (bool): Whether to include repo root.

    Returns:
        str: PYTHONPATH string.
    """
    base = root or repo_root()
    paths = []
    if include_root:
        paths.append(base)
    for src_path in package_src_paths(base):
        paths.append(src_path)
    return os.pathsep.join(str(path) for path in paths)


def apply_sys_path(root: Optional[Path] = None, include_root: bool = True) -> None:
    """Apply repo pythonpath entries to sys.path.

    Args:
        root (Optional[Path]): Repository root override.
        include_root (bool): Whether to include repo root.
    """
    base = root or repo_root()
    for entry in build_pythonpath(base, include_root=include_root).split(os.pathsep):
        if entry and entry not in sys.path:
            sys.path.insert(0, entry)


def apply_pythonpath(
    env: Optional[Dict[str, str]] = None,
    root: Optional[Path] = None,
    *,
    layout: Optional[RepoLayout] = None,
) -> Dict[str, str]:
    """Return an env mapping with repo PYTHONPATH applied.

    Args:
        env (Optional[Dict[str, str]]): Environment mapping to extend.
        root (Optional[Path]): Repository root override.
        layout (Optional[RepoLayout]): Optional layout overrides.

    Returns:
        Dict[str, str]: Environment mapping with PYTHONPATH configured.
    """
    target_env = dict(env or os.environ)
    base = root or repo_root()
    configure_pycache_prefix(base, layout=layout)
    target_env['PYTHONPATH'] = build_pythonpath(base)
    target_env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    if layout is None:
        pycache_root = resolve_pycache_dir(base)
    else:
        pycache_root = resolve_pycache_dir(
            base,
            var_dirname=layout.var_dirname,
            cache_dirname=layout.cache_dirname,
            pycache_dirname=layout.pycache_dirname,
        )
    pycache_root.mkdir(parents=True, exist_ok=True)
    target_env.setdefault('PYTHONPYCACHEPREFIX', str(pycache_root))
    if hasattr(sys, 'pycache_prefix') and not sys.pycache_prefix:
        with suppress(AttributeError, TypeError, ValueError):
            sys.pycache_prefix = str(pycache_root)
    if layout is None:
        hypothesis_root = resolve_hypothesis_dir(base)
    else:
        hypothesis_root = resolve_hypothesis_dir(
            base,
            var_dirname=layout.var_dirname,
            cache_dirname=layout.cache_dirname,
            hypothesis_dirname=layout.hypothesis_dirname,
        )
    hypothesis_root.mkdir(parents=True, exist_ok=True)
    current_hypothesis = target_env.get('HYPOTHESIS_STORAGE_DIRECTORY')
    if not current_hypothesis or _needs_hypothesis_override(current_hypothesis):
        target_env['HYPOTHESIS_STORAGE_DIRECTORY'] = str(hypothesis_root)
    _add_warning_filter(target_env)
    return target_env


# ============================================================================
# Private Helpers
# ============================================================================


def _add_warning_filter(target_env: Dict[str, str]) -> None:
    """Add default warning filters for newer Python versions.

    Args:
        target_env (Dict[str, str]): Environment mapping to update.

    Notes:
        Private helper.
    """
    if not is_python_at_least(3, 14):
        return
    entry = 'ignore::SyntaxWarning'
    current = target_env.get('PYTHONWARNINGS')
    if not current:
        target_env['PYTHONWARNINGS'] = entry
        return
    if entry in current:
        return
    target_env['PYTHONWARNINGS'] = '{0},{1}'.format(current, entry)


def _needs_hypothesis_override(value: str) -> bool:
    """Return whether hypothesis override is needed.

    Args:
        value (str): Hypothesis storage path value.

    Returns:
        bool: Whether override is needed.

    Notes:
        Private helper.
    """
    normalized = value.replace('\\', '/')
    return '/.hypothesis' in normalized or normalized.endswith('.hypothesis')
