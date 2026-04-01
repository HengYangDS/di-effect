"""Fail if git-visible repo-root entries drift outside the approved layout policy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.git.commands import git_ls_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.repo_root_layout_policy import REPO_ROOT_ALLOWED_DIRS
from di_effect_tooling.repo.repo_root_layout_policy import REPO_ROOT_ALLOWED_FILES
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'Repo root layout'

# ============================================================================
# Helpers
# ============================================================================


def _git_visible_paths(root: Path) -> Optional[List[Path]]:
    """Return git-visible repository files, including untracked non-ignored files."""
    return git_ls_files(root, ['.'], include_untracked=True, suffixes=None)


def _collect_root_entries(
    root: Path,
    paths: Sequence[Path],
) -> Tuple[List[str], List[str]]:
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


def _collect_issues(root: Path) -> List[str]:
    """Collect unexpected git-visible root entries."""
    visible_paths = _git_visible_paths(root)
    if visible_paths is None:
        return ['unable to resolve git-visible repository files']
    observed_dirs, observed_files = _collect_root_entries(root, visible_paths)
    allowed_dirs = frozenset(REPO_ROOT_ALLOWED_DIRS)
    allowed_files = frozenset(REPO_ROOT_ALLOWED_FILES)
    issues = [
        *['dir: {0}'.format(name) for name in observed_dirs if name not in allowed_dirs],
        *['file: {0}'.format(name) for name in observed_files if name not in allowed_files],
    ]
    return sorted(issues)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_check_failure_report(
            CHECK_TITLE,
            issues=issues,
            hint=(
                'register approved root entries in '
                '`.config/tooling/repo/repo_root_layout.toml` and sync '
                '`docs/guides/reference/repo-layout.md` before introducing them'
            ),
            issue_title='Unexpected entries',
        )
        return 1
    emit_check_success(CHECK_TITLE)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
