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
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_core.runtime.fingerprints.content import digest_text
from di_effect_stdlib.io.paths import relative_path
from di_effect_tooling.git.commands.refs import git_head_sha
from di_effect_tooling.repo.paths.strings import normalize_repo_paths
from di_effect_tooling.repo.runtime.changed_scope.resolution import control_plane_manifest_requested
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_effective_changed_scope_paths,
)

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
    head_sha = git_head_sha(root)
    if not head_sha:
        return None

    changed_paths = _load_changed_scope(root, env=env)
    if changed_paths is None:
        return None

    target_files, target_dirs = _build_target_scope(root, targets)
    static_paths, package_pyprojects = _build_static_scope(
        root=root,
        cache_input_paths=cache_input_paths,
        package_targets=package_targets,
        script_path=script_path,
    )
    dirty_hash = _hash_relevant_dirty_paths(
        root=root,
        changed_paths=changed_paths,
        static_paths=static_paths,
        package_pyprojects=package_pyprojects,
        target_files=target_files,
        target_dirs=target_dirs,
    )
    if dirty_hash is None:
        return None
    return {'head': head_sha, 'dirty': dirty_hash}


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_rel_paths(items: Iterable[str]) -> List[str]:
    return list(normalize_repo_paths(items))


def _load_changed_scope(
    root: Path,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[List[str]]:
    changed_scope = resolve_effective_changed_scope_paths(
        root,
        env=env,
        include_untracked=True,
    )
    if changed_scope is not None:
        return _normalize_rel_paths(changed_scope)
    if env is not None and not control_plane_manifest_requested(env=env):
        fallback_scope = resolve_effective_changed_scope_paths(
            root,
            env=None,
            include_untracked=True,
        )
        if fallback_scope is not None:
            return _normalize_rel_paths(fallback_scope)
    return None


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
    static_scope = set(_normalize_rel_paths(path.as_posix() for path in cache_input_paths))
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


def _hash_relevant_dirty_paths(
    *,
    root: Path,
    changed_paths: Sequence[str],
    static_paths: Set[str],
    package_pyprojects: Set[str],
    target_files: Set[str],
    target_dirs: Set[str],
) -> Optional[str]:
    tokens: List[str] = []
    for rel in _normalize_rel_paths(changed_paths):
        if not _is_relevant_path(
            rel,
            static_paths=static_paths,
            package_pyprojects=package_pyprojects,
            target_files=target_files,
            target_dirs=target_dirs,
        ):
            continue
        token = _dirty_token(root, rel)
        if token is None:
            return None
        tokens.append(token)
    return digest_text('\n'.join(sorted(tokens)))


def _is_relevant_path(
    rel: str,
    *,
    static_paths: Set[str],
    package_pyprojects: Set[str],
    target_files: Set[str],
    target_dirs: Set[str],
) -> bool:
    if rel in static_paths or rel in package_pyprojects or rel in target_files:
        return True
    return rel.endswith('.py') and any(
        rel == prefix or rel.startswith(prefix + '/') for prefix in target_dirs
    )


def _dirty_token(root: Path, rel: str) -> Optional[str]:
    candidate = root / rel
    if candidate.is_file():
        try:
            stat = candidate.stat()
        except OSError:
            return None
        return f'{rel}:{stat.st_mtime_ns}:{stat.st_size}'
    return f'{rel}:missing'
