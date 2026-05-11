"""Python path helpers for repo tooling.

Responsibility: Build and apply repo PYTHONPATH and runtime env defaults.
Usage: Call build_pythonpath/apply_pythonpath in command surfaces.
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

from di_effect_tooling.python.version import is_python_at_least
from di_effect_tooling.repo.layout.spec import RepoLayout
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.paths.state.cache import resolve_hypothesis_dir
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import configure_pycache_prefix

from .root import repo_root

# ============================================================================
# Public API
# ============================================================================


def build_pythonpath(root: Optional[Path] = None, include_root: bool = True) -> str:
    """Build the PYTHONPATH string for the repo."""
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
    """Build the repo PYTHONPATH string projected onto one mirrored target root."""
    base = root or repo_root()
    entries = [
        _map_pythonpath_entry(base, entry, target_root)
        for entry in _pythonpath_entries(base, include_root=include_root)
    ]
    return pathsep.join(entries)


def apply_sys_path(root: Optional[Path] = None, include_root: bool = True) -> None:
    """Apply repo pythonpath entries to sys.path."""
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
    bind_current_python: bool = True,
) -> Dict[str, str]:
    """Return an env mapping with repo PYTHONPATH applied."""
    target_env = dict(os.environ if env is None else env)
    base = root or repo_root()
    pycache_root = configure_pycache_prefix(base, layout=layout)
    target_env['PYTHONPATH'] = build_pythonpath(base)
    target_env['PATH'] = _prepend_env_path(target_env.get('PATH'), str(base))
    if bind_current_python:
        target_env.setdefault('DI_EFFECT_PYTHON', sys.executable)
    else:
        target_env.pop('DI_EFFECT_PYTHON', None)
    target_env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    if _ensure_directory(pycache_root):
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
    if not _ensure_directory(hypothesis_root):
        return target_env
    current_hypothesis = target_env.get('HYPOTHESIS_STORAGE_DIRECTORY')
    if not current_hypothesis or needs_hypothesis_storage_override(current_hypothesis):
        target_env['HYPOTHESIS_STORAGE_DIRECTORY'] = str(hypothesis_root)
    _add_warning_filter(target_env)
    return target_env


def needs_hypothesis_storage_override(value: str) -> bool:
    """Return whether one Hypothesis storage path should be replaced."""
    normalized = value.replace('\\', '/')
    return '/.hypothesis' in normalized or normalized.endswith('.hypothesis')


# ============================================================================
# Private Helpers
# ============================================================================


def _pythonpath_entries(base: Path, *, include_root: bool) -> List[Path]:
    paths: List[Path] = []
    if include_root:
        paths.append(base)
    paths.extend(package_src_paths(base))
    return paths


def _map_pythonpath_entry(base: Path, entry: Path, target_root: str) -> str:
    relative = entry.relative_to(base)
    target = PurePosixPath(normalize_slash_path(str(target_root)))
    if str(relative) in {'', '.'}:
        return str(target)
    return str(target.joinpath(PurePosixPath(relative.as_posix())))


def _ensure_directory(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        return False
    return True


def _prepend_env_path(current: Optional[str], entry: str) -> str:
    token = str(entry or '').strip()
    if not token:
        return str(current or '')
    parts = [part for part in str(current or '').split(os.pathsep) if part]
    return os.pathsep.join([token, *[part for part in parts if part != token]])


def _add_warning_filter(target_env: Dict[str, str]) -> None:
    if not is_python_at_least(3, 14):
        return
    entry = 'ignore::SyntaxWarning'
    current = target_env.get('PYTHONWARNINGS')
    if not current:
        target_env['PYTHONWARNINGS'] = entry
        return
    if entry in current:
        return
    target_env['PYTHONWARNINGS'] = f'{current},{entry}'
