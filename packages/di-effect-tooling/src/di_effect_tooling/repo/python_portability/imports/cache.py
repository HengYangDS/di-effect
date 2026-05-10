"""Portability-import cache repo-state helpers.

Responsibility: Build cheap repo-state summaries for portability-import cache hits.
Usage: Call compute_repo_state() before expensive fingerprint scans.
Boundary: Only reads git/worktree state and target metadata; never mutates cache state.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.paths import relative_path
from di_effect_tooling.repo.paths.strings import normalize_repo_paths
from di_effect_tooling.repo.runtime.changed_scope.repo_state import RepoStateScope

# ============================================================================
# Types and Constants
# ============================================================================

RepoState = Dict[str, str]
TargetScope = Tuple[Set[str], Set[str]]
StaticScope = Tuple[Set[str], Set[str]]

# ============================================================================
# Public API
# ============================================================================


def compute_repo_state(
    *,
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
    cache_input_paths: Sequence[Path],
    script_path: Path,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[RepoState]:
    """Return a cheap repo-state summary for portability-import cache checks."""
    return repo_state_scope(
        root=root,
        targets=targets,
        cache_input_paths=cache_input_paths,
        package_targets=package_targets,
        script_path=script_path,
    ).compute(root, env=env)


def repo_state_scope(
    *,
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
    cache_input_paths: Sequence[Path],
    script_path: Path,
) -> RepoStateScope:
    """Return the portability-import repo-state scope for a target set."""
    target_files, target_dirs = _build_target_scope(root, targets)
    static_paths, package_pyprojects = _build_static_scope(
        root=root,
        cache_input_paths=cache_input_paths,
        package_targets=package_targets,
        script_path=script_path,
    )
    static_scope = target_files | static_paths | package_pyprojects
    return RepoStateScope(
        path_globs=tuple(f'{path}/**/*.py' for path in sorted(target_dirs)),
        static_paths=tuple(root / rel for rel in sorted(static_scope)),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _build_target_scope(root: Path, targets: Sequence[Path]) -> TargetScope:
    target_files: Set[str] = set()
    target_dirs: Set[str] = set()
    for target in targets:
        rel = relative_path(target, root, resolve=True, fallback_unresolved=True)
        if rel is None:
            continue
        if target.is_file():
            if target.suffix == '.py':
                target_files.add(rel)
            continue
        target_dirs.add(rel.rstrip('/'))
    return target_files, target_dirs


def _build_static_scope(
    *,
    root: Path,
    cache_input_paths: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
    script_path: Path,
) -> StaticScope:
    static_scope = set(normalize_repo_paths(path.as_posix() for path in cache_input_paths))
    script_rel = relative_path(script_path, root, resolve=True, fallback_unresolved=True)
    if script_rel is not None:
        static_scope.add(script_rel)
    return static_scope, _package_pyprojects(root, package_targets)


def _package_pyprojects(root: Path, package_targets: Sequence[Tuple[Path, Path]]) -> Set[str]:
    package_pyprojects: Set[str] = set()
    for _package_src, package_dir in package_targets:
        rel = relative_path(
            package_dir / 'pyproject.toml',
            root,
            resolve=True,
            fallback_unresolved=True,
        )
        if rel is not None:
            package_pyprojects.add(rel)
    return package_pyprojects
