"""Repo-root layout issue collection helpers.

Responsibility: enforce the governed set of git-visible repository root entries.
Usage: import from package-owned CLI surfaces or focused regression tests.
Boundary: repository issue collection only; no CLI bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.policy.checks.artifacts.root.layout import REPO_ROOT_ALLOWED_DIRS
from di_effect_tooling.repo.policy.checks.artifacts.root.layout import REPO_ROOT_ALLOWED_FILES
from di_effect_tooling.repo.policy.checks.artifacts.root.layout import (
    REPO_ROOT_REQUIRED_ENTRYPOINT_READMES,
)
from di_effect_tooling.repo.policy.checks.artifacts.root.layout import (
    REPO_ROOT_REQUIRED_PROJECT_SURFACE_FILES,
)
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Repo root layout'
CHECK_HINT = (
    'register approved root entries in `.config/tooling/repo/repo_root_layout.toml` and sync '
    '`docs/guides/reference/repo-layout.md` before introducing them; governed top-level '
    'source surfaces must keep their README entrypoints'
)

# ============================================================================
# Public API
# ============================================================================


def git_visible_repo_paths(root: Path) -> list[Path] | None:
    """Return git-visible repository files, including untracked non-ignored files."""
    return git_ls_files(root, ['.'], include_untracked=True, suffixes=None)


def collect_repo_root_entries(
    root: Path,
    paths: Sequence[Path],
) -> tuple[list[str], list[str]]:
    """Split git-visible paths into root-directory and root-file names."""
    directories = set()
    files = set()
    for path in paths:
        try:
            rel_path = normalize_rel_path(path.relative_to(root).as_posix())
        except ValueError:
            continue
        if not rel_path or rel_path == '.':
            continue
        head, separator, _tail = rel_path.partition('/')
        if separator:
            directories.add(head)
        else:
            files.add(head)
    return sorted(directories), sorted(files)


def collect_repo_root_layout_issues(root: Path) -> list[str]:
    """Collect unexpected git-visible repository root entries."""
    visible_paths = git_visible_repo_paths(root)
    if visible_paths is None:
        return ['unable to resolve git-visible repository files']
    observed_dirs, observed_files = collect_repo_root_entries(root, visible_paths)
    allowed_dirs = frozenset(REPO_ROOT_ALLOWED_DIRS)
    allowed_files = frozenset(REPO_ROOT_ALLOWED_FILES)
    issues = [
        *[f'dir: {name}' for name in observed_dirs if name not in allowed_dirs],
        *[f'file: {name}' for name in observed_files if name not in allowed_files],
        *[
            f'entrypoint-readme: {path}'
            for path in REPO_ROOT_REQUIRED_ENTRYPOINT_READMES
            if not (root / path).is_file()
        ],
        *[
            f'project-surface: {path}'
            for path in REPO_ROOT_REQUIRED_PROJECT_SURFACE_FILES
            if not (root / path).is_file()
        ],
    ]
    return sorted(issues)
