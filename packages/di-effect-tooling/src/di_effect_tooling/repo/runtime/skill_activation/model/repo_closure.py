"""Skill-activation tracked repo-path closure checks.

Responsibility: enforce that activation contract path globs cover tracked repository paths.
Usage: called by the skill-activation contract policy rule engine.
Boundary: repo path closure only; contract loading and phase checks stay in their owners.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.paths.strings import relative_posix_path
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob

from .scope import activation_scope_paths
from .scope import match_skill_names

# ============================================================================
# Public API
# ============================================================================


def collect_repo_path_contract_issues(
    root: Path,
    rows: Sequence[Mapping[str, object]],
    *,
    policy_path: Path,
) -> List[str]:
    """Return tracked repo-path closure issues for activation contract rows."""
    try:
        tracked_paths = _tracked_repo_paths(root)
    except RuntimeError as exc:
        return [f'{policy_path.as_posix()}: {exc}']
    issues = _collect_uncovered_tracked_path_issues(rows, tracked_paths)
    issues.extend(_collect_stale_path_glob_issues(rows, tracked_paths, policy_path=policy_path))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _tracked_repo_paths(root: Path) -> Tuple[str, ...]:
    tracked = git_ls_files(root, ['.'], include_untracked=False, suffixes=None)
    if tracked is None:
        raise RuntimeError('unable to collect tracked repo paths via `git ls-files -- .`')
    return activation_scope_paths(tuple(relative_posix_path(root, path) for path in tracked))


def _collect_uncovered_tracked_path_issues(
    rows: Sequence[Mapping[str, object]],
    tracked_paths: Sequence[str],
) -> List[str]:
    issues: List[str] = []
    for rel_path in tracked_paths:
        if match_skill_names(rows, rel_path, matches_any_path_glob_fn=matches_any_path_glob):
            continue
        issues.append(
            f'{rel_path}: no tracked skill activation contract covers this tracked repo path'
        )
    return issues


def _collect_stale_path_glob_issues(
    rows: Sequence[Mapping[str, object]],
    tracked_paths: Sequence[str],
    *,
    policy_path: Path,
) -> List[str]:
    issues: List[str] = []
    for row in rows:
        skill_name = text_token(row.get('name'))
        if not skill_name:
            continue
        path_globs = row.get('path_globs')
        if not isinstance(path_globs, tuple):
            continue
        for pattern in path_globs:
            text = text_token(pattern)
            if not text:
                continue
            if any(matches_any_path_glob(path, (text,)) for path in tracked_paths):
                continue
            issues.append(
                f'{policy_path.as_posix()}: skill activation contract {skill_name!r} declares stale path_glob {text!r} '
                'that matches no tracked repo path'
            )
    return issues
