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

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.runtime.fingerprints.content import digest_text
from di_effect_stdlib.io.paths import relative_path
from di_effect_tooling.git.commands.refs import git_head_sha
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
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


@frozen
class RepoStateScope:
    """Declared repo-state scope for one cache owner."""

    path_globs: Sequence[str] = field(converter=tuple)
    exclude_globs: Sequence[str] = field(factory=tuple, converter=tuple)
    static_paths: Sequence[Path] = field(factory=tuple, converter=tuple)

    def compute(
        self,
        root: Path,
        *,
        env: Optional[Mapping[str, str]] = None,
    ) -> Optional[RepoState]:
        """Return the current repo-state summary for this scope."""
        return compute_globbed_repo_state(
            root,
            path_globs=self.path_globs,
            exclude_globs=self.exclude_globs,
            static_paths=self.static_paths,
            env=env,
        )

    def hit(
        self,
        root: Path,
        cached_state: object,
        current_state: Optional[Mapping[str, str]],
    ) -> bool:
        """Return whether a cached repo-state entry is still valid for this scope."""
        return repo_state_cache_hit(
            root,
            cached_state,
            current_state,
            path_globs=self.path_globs,
            exclude_globs=self.exclude_globs,
            static_paths=self.static_paths,
        )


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


def repo_state_cache_hit(
    root: Path,
    cached_state: object,
    current_state: Optional[Mapping[str, str]],
    *,
    path_globs: Sequence[str],
    exclude_globs: Sequence[str] = (),
    static_paths: Sequence[Path] = (),
) -> bool:
    """Return whether a cached repo-state entry is still valid.

    A changed ``HEAD`` alone does not make a scoped cache stale when the current
    dirty-state tokens still match and git reports no committed changes under
    the scoped pathspecs between the cached and current heads.
    """
    if not isinstance(cached_state, Mapping) or current_state is None:
        return False
    cached = {str(key): str(value) for key, value in cached_state.items()}
    current = {str(key): str(value) for key, value in current_state.items()}
    if cached == current:
        return True
    cached_head = cached.get('head', '')
    current_head = current.get('head', '')
    if not cached_head or not current_head:
        return False
    cached_non_head = {key: value for key, value in cached.items() if key != 'head'}
    current_non_head = {key: value for key, value in current.items() if key != 'head'}
    if cached_non_head != current_non_head:
        return False
    return _git_pathspec_diff_clean(
        root,
        cached_head,
        current_head,
        path_globs=tuple(normalize_repo_paths(path_globs)),
        exclude_globs=tuple(normalize_repo_paths(exclude_globs)),
        static_paths=_static_rel_paths(root, static_paths),
    )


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


def _git_pathspec_diff_clean(
    root: Path,
    old_head: str,
    new_head: str,
    *,
    path_globs: Sequence[str],
    exclude_globs: Sequence[str],
    static_paths: Set[str],
) -> bool:
    pathspecs = _git_diff_pathspecs(
        path_globs=path_globs,
        exclude_globs=exclude_globs,
        static_paths=static_paths,
    )
    if not pathspecs:
        return False
    result = run_command(
        [
            'git',
            'diff',
            '--quiet',
            '--ignore-cr-at-eol',
            old_head,
            new_head,
            '--',
            *pathspecs,
        ],
        cwd=root,
    )
    return command_exit_code(result) == 0


def _git_diff_pathspecs(
    *,
    path_globs: Sequence[str],
    exclude_globs: Sequence[str],
    static_paths: Set[str],
) -> Sequence[str]:
    includes = [_git_include_pathspec(pattern) for pattern in path_globs]
    includes.extend(sorted(static_paths))
    normalized_includes = _unique_non_empty(includes)
    if not normalized_includes:
        return ()
    excludes = [f':(exclude,glob){pattern}' for pattern in exclude_globs if pattern]
    return (*normalized_includes, *_unique_non_empty(excludes))


def _git_include_pathspec(pattern: str) -> str:
    token = str(pattern or '').strip()
    if not token or token in {'.', './', '**', '**/*'}:
        return '.'
    if any(marker in token for marker in ('*', '?', '[')):
        return f':(glob){token}'
    return token


def _unique_non_empty(values: Iterable[str]) -> Sequence[str]:
    seen = set()
    items = []
    for raw in values:
        token = str(raw or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        items.append(token)
    return tuple(items)
