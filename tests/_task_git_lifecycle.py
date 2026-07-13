"""Shared task-lifecycle git helpers for repo tooling tests."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path

from di_effect_tooling.process.commands.execution.run import run_command

# ============================================================================
# Public API
# ============================================================================


def run_git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return run_command(
        ['git', *args],
        cwd=root,
        check=check,
        capture_output=True,
        text=True,
    )


def init_repo(tmp_path: Path) -> Path:
    repo = tmp_path / 'di-effect'
    repo.mkdir(parents=True, exist_ok=True)
    run_git(repo, 'init')
    run_git(repo, 'config', 'user.email', 'test@example.com')
    run_git(repo, 'config', 'user.name', 'Test User')
    run_git(repo, 'config', 'commit.gpgsign', 'false')
    (repo / 'README.md').write_text('base\n', encoding='utf-8')
    run_git(repo, 'add', 'README.md')
    run_git(repo, 'commit', '-m', 'init')
    run_git(repo, 'branch', '-M', 'dev')
    return repo


def create_task_branch(repo: Path, *, branch_name: str = 'task/demo') -> None:
    run_git(repo, 'checkout', '-b', branch_name)
    (repo / 'README.md').write_text('task branch\n', encoding='utf-8')
    run_git(repo, 'commit', '-am', 'task branch commit')
    run_git(repo, 'checkout', 'dev')


def add_task_worktree(repo: Path, tmp_path: Path, *, branch_name: str = 'task/demo') -> Path:
    task_worktree = tmp_path / 'di-effect-task-demo'
    run_git(repo, 'worktree', 'add', str(task_worktree), branch_name)
    return task_worktree
