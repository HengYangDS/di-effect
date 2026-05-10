"""Changed-scope repository-state summaries for cache validation.

Responsibility: derive coarse cache-validity tokens from HEAD and relevant dirty paths.
Usage: import from cache-owning surfaces that need fast hot-path cache probes.
Boundary: repo-state fingerprints only; concrete policy fingerprints and cache IO stay with owners.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_core.runtime.fingerprints.content import digest_text
from di_effect_stdlib.io.paths import relative_path
from di_effect_tooling.git.commands.refs import git_head_sha
from di_effect_tooling.repo.paths.strings import normalize_repo_paths
from di_effect_tooling.repo.runtime.changed_scope.resolution import control_plane_manifest_requested
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_effective_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob

# ============================================================================
# Types and Constants
# ============================================================================

RepoState = Dict[str, str]

# ============================================================================
# Public API
# ============================================================================


def compute_globbed_repo_state(
    root: Path,
    *,
    path_globs: Sequence[str],
    exclude_globs: Sequence[str] = (),
    static_paths: Sequence[Path] = (),
    env: Optional[Mapping[str, str]] = None,
) -> Optional[RepoState]:
    """Return a cheap repo-state summary for glob-scoped cache probes."""
    head_sha = git_head_sha(root)
    if not head_sha:
        return None
    changed_paths = _load_changed_scope(root, env=env)
    if changed_paths is None:
        return None
    static_rel_paths = _static_rel_paths(root, static_paths)
    dirty_hash = _hash_relevant_dirty_paths(
        root=root,
        changed_paths=changed_paths,
        static_paths=static_rel_paths,
        path_globs=tuple(normalize_repo_paths(path_globs)),
        exclude_globs=tuple(normalize_repo_paths(exclude_globs)),
    )
    if dirty_hash is None:
        return None
    return {'head': head_sha, 'dirty': dirty_hash}


# ============================================================================
# Private Helpers
# ============================================================================


def _load_changed_scope(
    root: Path,
    *,
    env: Optional[Mapping[str, str]],
) -> Optional[Sequence[str]]:
    changed_scope = resolve_effective_changed_scope_paths(
        root,
        env=env,
        include_untracked=True,
    )
    if changed_scope is not None:
        return normalize_repo_paths(changed_scope)
    if env is None or control_plane_manifest_requested(env=env):
        return None
    fallback_scope = resolve_effective_changed_scope_paths(
        root,
        env=None,
        include_untracked=True,
    )
    if fallback_scope is None:
        return None
    return normalize_repo_paths(fallback_scope)


def _static_rel_paths(root: Path, paths: Sequence[Path]) -> Set[str]:
    rel_paths: Set[str] = set()
    for path in paths:
        rel = relative_path(path, root, resolve=True, fallback_unresolved=True)
        if rel is not None:
            rel_paths.add(rel)
    return rel_paths


def _hash_relevant_dirty_paths(
    *,
    root: Path,
    changed_paths: Iterable[str],
    static_paths: Set[str],
    path_globs: Sequence[str],
    exclude_globs: Sequence[str],
) -> Optional[str]:
    tokens = []
    for rel in normalize_repo_paths(changed_paths):
        if exclude_globs and matches_any_path_glob(rel, exclude_globs):
            continue
        if rel not in static_paths and not matches_any_path_glob(rel, path_globs):
            continue
        token = _dirty_token(root, rel)
        if token is None:
            return None
        tokens.append(token)
    return digest_text('\n'.join(sorted(tokens)))


def _dirty_token(root: Path, rel: str) -> Optional[str]:
    candidate = root / rel
    if candidate.is_file():
        try:
            stat = candidate.stat()
        except OSError:
            return None
        return f'{rel}:{stat.st_mtime_ns}:{getattr(stat, "st_ctime_ns", 0)}:{stat.st_size}'
    return f'{rel}:missing'
