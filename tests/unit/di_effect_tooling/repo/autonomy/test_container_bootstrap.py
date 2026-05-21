"""Tests for autonomy container bootstrap."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

import pytest

import di_effect_tooling.repo.autonomy.container.__main__ as module
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Tests
# ============================================================================


def test_run_bootstrap_prepares_repo_pythonpath_without_exec() -> None:
    env = {}

    assert module.run_bootstrap(('python', '-c', 'pass'), env=env) == 0

    entries = str(env['PYTHONPATH']).split(os.pathsep)
    assert str(repo_root()) in entries
    assert any(entry.endswith('packages/di-effect-tooling/src') for entry in entries)


def test_run_bootstrap_projects_linked_worktree_gitdir(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace = tmp_path / 'task-worktree'
    workspace.mkdir()
    host_worktrees = tmp_path / 'host-worktrees'
    projected_gitdir = host_worktrees / 'primary' / '.git' / 'worktrees' / 'task-worktree'
    projected_gitdir.mkdir(parents=True)
    host_parent = tmp_path / 'host-parent'
    write_text(
        workspace / '.git',
        f'gitdir: {host_parent.as_posix()}/primary/.git/worktrees/task-worktree\n',
    )
    write_text(projected_gitdir / 'commondir', '../..\n')
    monkeypatch.setattr(module, 'repo_root', lambda: workspace)
    env = {'DI_EFFECT_HOST_WORKTREES_ROOT': host_worktrees.as_posix()}

    assert module.run_bootstrap(('python', '-c', 'pass'), env=env) == 0

    assert 'GIT_DIR' not in env
    assert 'GIT_WORK_TREE' not in env
    assert host_parent.is_symlink()
    assert (host_parent / 'primary' / '.git' / 'worktrees' / 'task-worktree').exists()
