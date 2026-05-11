"""Skill-activation path-scope runtime helpers.

Responsibility: normalize repo-relative path scopes and resolve matching tracked skill contracts.
Usage: import from activation runtime, hooks, or governance checks that need stable scope semantics.
Boundary: path normalization and contract matching only; policy loading and manifest I/O stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.process.changed_scope import is_volatile_changed_scope_artifact_path
from di_effect_tooling.repo.paths.strings import normalize_repo_path
from di_effect_tooling.repo.paths.strings import normalize_repo_paths
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob

# ============================================================================
# Types and Constants
# ============================================================================

_PathGlobMatcher = Callable[[str, Sequence[str]], bool]

# ============================================================================
# Public API
# ============================================================================


def resolve_requested_paths(
    root: Path,
    *,
    explicit_paths: Sequence[str],
    use_changed_scope: bool,
    git_changed_files_fn: Callable[..., Optional[Sequence[str]]],
    include_untracked: bool = False,
) -> Tuple[str, ...]:
    """Resolve one ordered path set from explicit args and optional changed-scope routing."""
    merged_paths: List[str] = list(explicit_paths)
    if use_changed_scope:
        changed_paths = git_changed_files_fn(
            root,
            base=None,
            head=None,
            include_untracked=include_untracked,
        )
        if changed_paths is None:
            raise RuntimeError('failed to resolve changed-scope paths from manifest or git state')
        merged_paths = [*changed_paths, *merged_paths]
    return normalize_paths(merged_paths)


def activation_scope_paths(paths: Sequence[object]) -> Tuple[str, ...]:
    """Return normalized scope paths after dropping volatile changed-scope artifacts."""
    return tuple(
        path for path in normalize_paths(paths) if not is_volatile_changed_scope_artifact_path(path)
    )


def match_skill_names(
    rows: Sequence[Mapping[str, object]],
    rel_path: str,
    *,
    matches_any_path_glob_fn: _PathGlobMatcher = matches_any_path_glob,
) -> Tuple[str, ...]:
    """Return ordered skill names that match one repo-relative path."""
    normalized_path = normalize_repo_path(rel_path)
    matches = []
    for row in rows:
        globs = row.get('path_globs') if isinstance(row, Mapping) else ()
        if not isinstance(globs, (list, tuple)):
            continue
        if matches_any_path_glob_fn(
            normalized_path,
            tuple(str(pattern) for pattern in globs),
        ):
            token = text_token(row.get('name'))
            if token:
                matches.append(token)
    return tuple(matches)


def path_match_lines(
    rows: Sequence[Mapping[str, object]],
    paths: Sequence[str],
    *,
    matches_any_path_glob_fn: _PathGlobMatcher = matches_any_path_glob,
) -> List[str]:
    """Return human-readable skill-activation match lines for one path set."""
    lines: List[str] = []
    for path in normalize_paths(paths):
        skill_names = match_skill_names(
            rows,
            path,
            matches_any_path_glob_fn=matches_any_path_glob_fn,
        )
        if not skill_names:
            continue
        lines.append('Skill activation: {} -> {}'.format(path, ', '.join(skill_names)))
    return lines


def normalize_paths(paths: Sequence[object]) -> Tuple[str, ...]:
    """Return ordered unique normalized repo-relative paths."""
    return normalize_repo_paths(paths)
