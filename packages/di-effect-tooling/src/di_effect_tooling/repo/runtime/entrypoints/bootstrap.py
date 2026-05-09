"""Repository bootstrap helpers.

Responsibility: configure sys.path, pycache, and warnings for repo entrypoints.
Usage: call `bootstrap_entrypoint(...)` before running repo utilities.
Boundary: no external command execution; only local cache setup.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import os
import sys
import warnings
from pathlib import Path
from typing import List
from typing import Optional
from typing import Set

from di_effect_tooling.python.version import is_python_at_least
from di_effect_tooling.repo.layout.spec import RepoLayout
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.paths.state.cache import resolve_pycache_dir
from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_PYCACHE_ENV = 'PYTHONPYCACHEPREFIX'

# ============================================================================
# Public API
# ============================================================================


def resolve_pycache_root(
    repo_root: Path,
    *,
    layout: Optional[RepoLayout] = None,
) -> Path:
    """Return the canonical repo pycache root for one runtime context."""
    if layout is None:
        return resolve_pycache_dir(repo_root)
    return resolve_pycache_dir(
        repo_root,
        var_dirname=layout.var_dirname,
        cache_dirname=layout.cache_dirname,
        pycache_dirname=layout.pycache_dirname,
    )


def configure_pycache_prefix(
    repo_root: Path,
    *,
    layout: Optional[RepoLayout] = None,
) -> Path:
    """Configure the pycache prefix for repo entrypoints."""
    pycache_root = resolve_pycache_root(repo_root, layout=layout)
    sys.dont_write_bytecode = True
    if not _supports_runtime_pycache_prefix():
        return pycache_root
    if sys.pycache_prefix:
        active_root = Path(str(sys.pycache_prefix))
        os.environ.setdefault(_PYCACHE_ENV, str(active_root))
        sys.dont_write_bytecode = False
        return active_root
    if not _ensure_directory(pycache_root):
        return pycache_root
    os.environ.setdefault(_PYCACHE_ENV, str(pycache_root))
    try:
        sys.pycache_prefix = str(pycache_root)
    except (AttributeError, TypeError, ValueError):
        return pycache_root
    sys.dont_write_bytecode = False
    return pycache_root


def configure_warning_filters() -> None:
    """Configure warning filters for newer Python versions."""
    if not is_python_at_least(3, 14):
        return
    warnings.filterwarnings(
        'ignore',
        category=SyntaxWarning,
    )


def bootstrap_entrypoint(entrypoint_path: Path, *, include_packages: bool = True) -> Path:
    """Return repo root after configuring sys.path, pycache, and packages."""
    repo_root = resolve_repo_root(entrypoint_path)
    root_value = str(repo_root)
    if root_value not in sys.path:
        sys.path.insert(0, root_value)
    configure_warning_filters()
    configure_pycache_prefix(repo_root)
    if include_packages:
        _add_package_paths(repo_root)
    _sanitize_sys_path(repo_root)
    importlib.invalidate_caches()
    return repo_root


def bootstrap_repo_paths(start: Optional[Path] = None, *, include_packages: bool = True) -> Path:
    """Return repo root after bootstrapping repo and package import paths."""
    if start is None:
        start = Path(str(sys._getframe(1).f_globals['__file__']))
    return bootstrap_entrypoint(start, include_packages=include_packages)


# ============================================================================
# Private Helpers
# ============================================================================


def _supports_runtime_pycache_prefix() -> bool:
    return hasattr(sys, 'pycache_prefix') and not is_python_at_least(3, 14)


def _ensure_directory(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        return False
    return True


def _add_package_paths(repo_root: Path) -> None:
    for src in package_src_paths(repo_root):
        src_value = str(src)
        if src_value not in sys.path:
            sys.path.insert(0, src_value)


def _sanitize_sys_path(repo_root: Path) -> None:
    """Demote nested repo subdirectories behind external interpreter paths.

    Notes:
        Direct entrypoint execution prepends one nested script directory to ``sys.path``.
        That makes repo-internal folders able to shadow stdlib or site-packages
        modules. Keep the canonical repo root and tracked package ``src/`` entries at
        the front, preserve external interpreter paths next, and move remaining
        repo-internal nested directories after canonical roots for bootstrap lookup only.
    """
    canonical_entries = {
        _normalized_sys_path_entry(str(repo_root)),
        *(_normalized_sys_path_entry(str(src)) for src in package_src_paths(repo_root)),
    }
    canonical_bucket = []
    external_bucket = []
    nested_repo_bucket = []
    for entry in list(sys.path):
        normalized = _normalized_sys_path_entry(entry)
        if normalized in canonical_entries:
            canonical_bucket.append(entry)
            continue
        if _is_nested_repo_entry(normalized, repo_root):
            nested_repo_bucket.append(entry)
            continue
        external_bucket.append(entry)
    sys.path[:] = _dedupe_sys_path_entries(canonical_bucket + external_bucket + nested_repo_bucket)


def _dedupe_sys_path_entries(entries: List[str]) -> List[str]:
    deduped: List[str] = []
    seen: Set[Path] = set()
    for entry in entries:
        normalized = _normalized_sys_path_entry(entry)
        if normalized in seen:
            continue
        deduped.append(entry)
        seen.add(normalized)
    return deduped


def _normalized_sys_path_entry(entry: str) -> Path:
    token = entry if entry else os.curdir
    return Path(token).expanduser().resolve()


def _is_nested_repo_entry(entry: Path, repo_root: Path) -> bool:
    return entry != repo_root and entry.is_relative_to(repo_root)
