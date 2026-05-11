"""Dirty-worktree scope capture helpers.

Responsibility: capture staged, unstaged, and untracked checkout scope for handoff.
Usage: import from primary/task handoff orchestrators and closeout state models.
Boundary: scope capture only; branch resolution and file transfer stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.checked import command_failure_message

# ============================================================================
# Public API
# ============================================================================


@frozen
class DirtyWorktreeScope:
    """Captured dirty-scope payload for one checkout."""

    staged_patch: str
    unstaged_patch: str
    tracked_paths: Tuple[str, ...]
    untracked_paths: Tuple[str, ...]

    @property
    def has_changes(self) -> bool:
        """Return whether the scope contains any tracked or untracked changes."""
        return bool(
            self.staged_patch or self.unstaged_patch or self.tracked_paths or self.untracked_paths
        )


def collect_dirty_worktree_scope(root: Path) -> DirtyWorktreeScope:
    """Capture staged, unstaged, and untracked changes for one checkout."""
    staged_patch = _git_text(root, ['diff', '--binary', '--cached', '--'])
    unstaged_patch = _git_text(root, ['diff', '--binary', '--'])
    tracked_paths = _combine_paths(
        _git_lines(root, ['diff', '--name-only', '--find-renames', '--cached', '--']),
        _git_lines(root, ['diff', '--name-only', '--find-renames', '--']),
    )
    untracked_paths = tuple(_git_lines(root, ['ls-files', '--others', '--exclude-standard', '--']))
    return DirtyWorktreeScope(
        staged_patch=staged_patch,
        unstaged_patch=unstaged_patch,
        tracked_paths=tracked_paths,
        untracked_paths=untracked_paths,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _git_text(root: Path, args: List[str]) -> str:
    result = run_command(
        ['git', *args],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    if command_ok(result):
        return command_stdout(result)
    raise RuntimeError(
        command_failure_message(
            'run git {}'.format(' '.join(args)),
            result,
            default_detail='unknown',
        )
    )


def _git_lines(root: Path, args: List[str]) -> Tuple[str, ...]:
    return tuple(line.strip() for line in _git_text(root, args).splitlines() if line.strip())


def _combine_paths(*groups: Tuple[str, ...]) -> Tuple[str, ...]:
    combined = []
    seen = set()
    for group in groups:
        for path in group:
            if path in seen:
                continue
            seen.add(path)
            combined.append(path)
    return tuple(combined)
