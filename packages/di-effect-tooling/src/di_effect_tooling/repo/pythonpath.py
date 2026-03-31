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
from pathlib import PurePosixPath
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.python.runtime import is_python_at_least
from di_effect_tooling.repo.bootstrap import configure_pycache_prefix
from di_effect_tooling.repo.layout_spec import RepoLayout
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.paths.cache import resolve_hypothesis_dir
from di_effect_tooling.repo.paths.cache import resolve_pycache_dir
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'apply_pythonpath',
    'apply_sys_path',
    'build_mapped_pythonpath',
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
    return os.pathsep.join(
        str(path) for path in _pythonpath_entries(base, include_root=include_root)
    )


def build_mapped_pythonpath(
    root: Optional[Path],
    target_root: str,
    *,
    include_root: bool = True,
    pathsep: str = os.pathsep,
) -> str:
    """Build the repo PYTHONPATH string projected onto one mirrored target root.

    Args:
        root (Optional[Path]): Source repository root override.
        target_root (str): Mirrored target root that preserves repo-relative layout.
        include_root (bool): Whether to include the mirrored repo root itself.
        pathsep (str): Separator used between path entries.

    Returns:
        str: Target-root-projected PYTHONPATH string.
    """
    base = root or repo_root()
    entries = [
        _map_pythonpath_entry(base, entry, target_root)
        for entry in _pythonpath_entries(base, include_root=include_root)
    ]
    return pathsep.join(entries)


def apply_sys_path(root: Optional[Path] = None, include_root: bool = True) -> None:
    """Apply repo pythonpath entries to sys.path.

    Args:
        root (Optional[Path]): Repository root override.
        include_root (bool): Whether to include repo root.
    """
    base = root or repo_root()
    for entry in _pythonpath_entries(base, include_root=include_root):
        token = str(entry)
        if token and token not in sys.path:
            sys.path.insert(0, token)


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


def _pythonpath_entries(base: Path, *, include_root: bool) -> List[Path]:
    """Return repo PYTHONPATH entries as absolute source-side paths.

    Args:
        base (Path): Repository root used to resolve source entries.
        include_root (bool): Whether to include the repository root itself.

    Returns:
        List[Path]: Ordered absolute source-side PYTHONPATH entries.
    """
    paths: List[Path] = []
    if include_root:
        paths.append(base)
    paths.extend(package_src_paths(base))
    return paths


def _map_pythonpath_entry(base: Path, entry: Path, target_root: str) -> str:
    """Project one source-side PYTHONPATH entry onto a mirrored target root.

    Args:
        base (Path): Repository root used as the relative source anchor.
        entry (Path): One source-side PYTHONPATH entry to project.
        target_root (str): Mirrored checkout root path in slash-normalized form.

    Returns:
        str: Mirrored PYTHONPATH entry rooted under ``target_root``.
    """
    relative = entry.relative_to(base)
    target = PurePosixPath(normalize_slash_path(str(target_root)))
    if str(relative) in {'', '.'}:
        return str(target)
    return str(target.joinpath(PurePosixPath(relative.as_posix())))


def _add_warning_filter(target_env: Dict[str, str]) -> None:
    """Add default warning filters for newer Python versions.

    Args:
        target_env (Dict[str, str]): Environment mapping to update.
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
    """
    normalized = value.replace('\\', '/')
    return '/.hypothesis' in normalized or normalized.endswith('.hypothesis')
