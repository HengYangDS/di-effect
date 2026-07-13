"""Task-branch git runtime helpers.

Responsibility: resolve git metadata paths and run git commands with optional hook isolation.
Usage: import from task-branch lifecycle modules and workflow adapters.
Boundary: runtime execution only; replay and promotion policy stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from collections.abc import Callable
from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Types and Constants
# ============================================================================

_DISABLED_HOOKS_DIRNAME = 'no-hooks'
_GITDIR_FILE_PREFIX = 'gitdir:'
RunGit = Callable[..., subprocess.CompletedProcess]
RunCommand = Callable[..., subprocess.CompletedProcess]
GitRefExists = Callable[[Path, str], bool]
GitIsDirty = Callable[[Path], bool | None]
IsAncestor = Callable[..., bool]
RevParse = Callable[..., str | None]

# ============================================================================
# Public API
# ============================================================================


def resolve_git_dir(root: Path) -> Path:
    """Resolve the concrete git directory for a checkout or linked worktree."""
    git_entry = root / '.git'
    if git_entry.is_dir():
        return git_entry.resolve()
    if git_entry.is_file():
        payload = read_text(git_entry, encoding='utf-8').strip()
        if not payload.lower().startswith(_GITDIR_FILE_PREFIX):
            message = f'Malformed .git file at {git_entry}.'
            raise RuntimeError(message)
        raw_git_dir = payload[len(_GITDIR_FILE_PREFIX) :].strip()
        if not raw_git_dir:
            message = f'Malformed .git file at {git_entry}.'
            raise RuntimeError(message)
        git_dir = Path(raw_git_dir)
        if not git_dir.is_absolute():
            git_dir = (git_entry.parent / git_dir).resolve()
        return git_dir.resolve()
    message = f'Git metadata is missing for checkout: {root}'
    raise RuntimeError(message)


def disabled_hooks_path(root: Path) -> Path:
    """Return the empty hooks directory used to isolate integration plumbing."""
    hooks_path = (resolve_git_dir(root) / _DISABLED_HOOKS_DIRNAME).resolve()
    hooks_path.mkdir(parents=True, exist_ok=True)
    return hooks_path


def run_git(
    root: Path,
    args: Sequence[str],
    *,
    capture_output: bool,
    run_command_fn: RunCommand,
    disable_hooks: bool = False,
) -> subprocess.CompletedProcess:
    """Run one git command inside the repository checkout."""
    command = ['git']
    if disable_hooks:
        command.extend(
            [
                '-c',
                'commit.gpgsign=false',
                '-c',
                f'core.hooksPath={disabled_hooks_path(root).as_posix()}',
            ]
        )
    command.extend(list(args))
    return run_command_fn(
        command,
        cwd=root,
        capture_output=capture_output,
        encoding='utf-8',
    )
