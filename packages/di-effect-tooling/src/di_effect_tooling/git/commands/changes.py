"""Git changed-scope and diff-base helpers.

Responsibility: resolve changed files and diff-base policy for repo tooling.
Usage: import from ``di_effect_tooling.git.commands.changes``.
Boundary: changed-file scope only; no direct public ref-listing exports.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.config.env import get_env
from di_effect_tooling.process.changed_scope import is_volatile_changed_scope_artifact_path
from di_effect_tooling.process.changed_scope import load_changed_scope_paths

from .files import _git_lines
from .refs import git_ref_exists
from .refs import resolve_remote_default_branch
from .refs import resolve_upstream

# ============================================================================
# Types and Constants
# ============================================================================

_GENERIC_DIFF_BASE_FALLBACK = ('HEAD~1', 'HEAD')
_CHANGED_SCOPE_DIFF_FILTER = '--diff-filter=ACDMRT'

# ============================================================================
# Public API
# ============================================================================


def git_changed_files(
    root: Path,
    base: Optional[str],
    head: Optional[str],
    *,
    include_untracked: bool = True,
    allow_bound_scope: bool = True,
) -> Optional[List[str]]:
    """Return changed files between refs or working tree."""
    if allow_bound_scope and not base and not head:
        changed_scope = load_changed_scope_paths(root)
        if changed_scope is not None:
            return list(changed_scope)
    if base:
        return _git_changed_between_refs(root, base=base, head=head)
    return _git_changed_working_tree(root, include_untracked=include_untracked)


def resolve_diff_base(
    root: Path,
    base: Optional[str],
    *,
    use_upstream: bool = True,
    fallback: Optional[Sequence[str]] = None,
) -> str:
    """Resolve diff base ref with env and upstream fallbacks."""
    preferred = _resolve_preferred_diff_base(root, base=base, use_upstream=use_upstream)
    if preferred is not None:
        return preferred
    return _resolve_fallback_diff_base(root, fallback=fallback)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_preferred_diff_base(
    root: Path,
    *,
    base: Optional[str],
    use_upstream: bool,
) -> Optional[str]:
    if base:
        return base
    env_base = get_env('DI_EFFECT_DIFF_BASE', default=None)
    if isinstance(env_base, str) and env_base:
        return env_base
    if use_upstream:
        upstream = resolve_upstream(root)
        if upstream:
            return upstream
    return resolve_remote_default_branch(root)


def _resolve_fallback_diff_base(root: Path, *, fallback: Optional[Sequence[str]]) -> str:
    for candidate in _diff_base_candidates(fallback):
        if git_ref_exists(root, candidate):
            return candidate
    return 'HEAD'


def _diff_base_candidates(fallback: Optional[Sequence[str]]) -> Tuple[str, ...]:
    if fallback is None:
        return _GENERIC_DIFF_BASE_FALLBACK
    seen = set()
    merged: List[str] = []
    for candidate in [*fallback, *_GENERIC_DIFF_BASE_FALLBACK]:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        merged.append(candidate)
    return tuple(merged)


def _git_changed_between_refs(
    root: Path,
    *,
    base: str,
    head: Optional[str],
) -> Optional[List[str]]:
    args = ['diff', '--name-only', '--ignore-cr-at-eol', base]
    if head:
        args.append(head)
    return _git_lines(root, args)


def _git_changed_working_tree(root: Path, *, include_untracked: bool) -> Optional[List[str]]:
    tracked = _git_lines(
        root,
        ['diff', '--name-only', '--ignore-cr-at-eol', _CHANGED_SCOPE_DIFF_FILTER],
    )
    if tracked is None:
        return None
    tracked_cached = _git_lines(
        root,
        ['diff', '--name-only', '--ignore-cr-at-eol', '--cached', _CHANGED_SCOPE_DIFF_FILTER],
    )
    if tracked_cached is None:
        return None
    untracked: List[str] = []
    if include_untracked:
        untracked_result = _git_lines(root, ['ls-files', '--others', '--exclude-standard'])
        if untracked_result is None:
            return None
        untracked = untracked_result
    return _unique_non_empty(tracked + tracked_cached + untracked)


def _unique_non_empty(items: Sequence[str]) -> List[str]:
    ordered: List[str] = []
    seen = set()
    for raw in items:
        token = str(raw or '').strip()
        if not token or token in seen or is_volatile_changed_scope_artifact_path(token):
            continue
        seen.add(token)
        ordered.append(token)
    return ordered
