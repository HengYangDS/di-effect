#!/usr/bin/env python
"""Cleanup merged local legacy agent branches and merged origin/agents/* branches."""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
import subprocess
import sys
from contextlib import suppress
from pathlib import Path
from typing import Iterable
from typing import List

# ============================================================================
# Config
# ============================================================================

PROTECTED_BRANCHES = {'dev', 'master', 'main'}
AGENTS_PREFIX = 'origin/agents/'
LOCAL_AGENT_PREFIX = 'agents/'
TASK_PREFIX = 'task/'
SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent

# ============================================================================
# Helpers
# ============================================================================


def _env_flag(name: str, default: bool) -> bool:
    """Resolve boolean-like environment flags."""
    raw = os.environ.get(name)
    if raw is None:
        return default
    value = raw.strip().lower()
    return value in {'1', 'true', 'yes', 'y', 'on'}


def _emit(message: str, *, quiet: bool) -> None:
    """Emit log lines when not quiet."""
    if not quiet:
        sys.stdout.write(f'{message}\n')


def _run_git(
    args: Iterable[str], *, check: bool, capture: bool = True
) -> subprocess.CompletedProcess:
    """Run a git command from the repository root."""
    git_executable = shutil.which('git')
    if not git_executable:
        raise OSError('git executable not found on PATH')
    return subprocess.run(  # noqa: S603 - git executable is resolved via shutil.which
        [git_executable, *args],
        cwd=str(REPO_ROOT),
        check=check,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        universal_newlines=True,
    )


def _current_branch() -> str:
    """Resolve current branch name."""
    try:
        result = _run_git(['rev-parse', '--abbrev-ref', 'HEAD'], check=True)
    except (OSError, subprocess.CalledProcessError):
        return ''
    return (result.stdout or '').strip()


def _parse_branch_lines(raw: str) -> List[str]:
    """Parse `git branch` output into branch names."""
    names: List[str] = []
    for line in (raw or '').splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        # Remove leading marker from `git branch` output (`* branch`).
        if stripped.startswith('*'):
            stripped = stripped[1:].strip()
        names.append(stripped)
    return names


def _active_worktree_branches() -> List[str]:
    """Return local branch names currently checked out in any active worktree."""
    try:
        payload = _run_git(['worktree', 'list', '--porcelain'], check=False).stdout
    except OSError:
        return []
    branches: List[str] = []
    for line in (payload or '').splitlines():
        stripped = line.strip()
        if not stripped.startswith('branch '):
            continue
        ref = stripped[len('branch ') :].strip()
        if ref.startswith('refs/heads/'):
            ref = ref[len('refs/heads/') :]
        if not ref or ref == 'HEAD':
            continue
        branches.append(ref)
    return branches


def _delete_local(branches: List[str], *, dry_run: bool, quiet: bool) -> None:
    """Delete merged local branches."""
    if not branches:
        return
    if dry_run:
        _emit('Local branches to delete:', quiet=quiet)
        for branch in branches:
            _emit(branch, quiet=quiet)
        return
    for branch in branches:
        try:
            _run_git(['branch', '-d', branch], check=False)
        except OSError:
            continue
    _emit('Deleted local branches:', quiet=quiet)
    for branch in branches:
        _emit(branch, quiet=quiet)


def _delete_remote_agents(branches: List[str], *, dry_run: bool, quiet: bool) -> None:
    """Delete merged remote branches under origin/agents/*."""
    if not branches:
        return
    if dry_run:
        _emit('Remote branches to delete (origin/agents/*):', quiet=quiet)
        for branch in branches:
            _emit(branch, quiet=quiet)
        return
    for remote_branch in branches:
        branch = (
            remote_branch[len('origin/') :]
            if remote_branch.startswith('origin/')
            else remote_branch
        )
        try:
            _run_git(['push', 'origin', '--delete', branch], check=False)
        except OSError:
            continue
    _emit('Deleted remote branches (origin/agents/*):', quiet=quiet)
    for branch in branches:
        _emit(branch, quiet=quiet)


def _run_maintenance() -> None:
    """Run lightweight git maintenance."""
    try:
        _run_git(['maintenance', 'run', '--auto', '--quiet'], check=False)
    except OSError:
        return


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Hook entrypoint."""
    quiet = _env_flag('QUIET', default=False)
    dry_run = _env_flag('DRY_RUN', default=False)

    current_branch = _current_branch()
    if current_branch not in PROTECTED_BRANCHES:
        return 0

    if dry_run:
        _emit('DRY_RUN=1: skipping fetch --prune; remote refs may be stale.', quiet=quiet)
    else:
        with suppress(OSError):
            _run_git(['fetch', '--prune', '--prune-tags', '--quiet'], check=False)

    try:
        merged_local_raw = _run_git(['branch', '--merged'], check=False).stdout
    except OSError:
        merged_local_raw = ''
    active_worktree_branches = set(_active_worktree_branches())
    merged_local = [
        name
        for name in _parse_branch_lines(merged_local_raw)
        if name not in PROTECTED_BRANCHES
        and name.startswith(LOCAL_AGENT_PREFIX)
        and not name.startswith(TASK_PREFIX)
        and name not in active_worktree_branches
    ]
    _delete_local(merged_local, dry_run=dry_run, quiet=quiet)

    try:
        merged_remote_raw = _run_git(['branch', '-r', '--merged'], check=False).stdout
    except OSError:
        merged_remote_raw = ''
    merged_agents = [
        name for name in _parse_branch_lines(merged_remote_raw) if name.startswith(AGENTS_PREFIX)
    ]
    _delete_remote_agents(merged_agents, dry_run=dry_run, quiet=quiet)

    _run_maintenance()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
