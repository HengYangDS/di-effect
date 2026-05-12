"""Focused behavior coverage for workspace branch cleanup."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.workspace.branch_cleanup as branch_cleanup
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_branch_cleanup_ignores_linked_worktree_marker(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    commands = []

    def _run_command(command: object, **_kwargs: object) -> object:
        command_list = list(command)
        commands.append(command_list)
        if command_list == ['git', 'worktree', 'list', '--porcelain']:
            return TestNamespace(
                returncode=0,
                stdout=(
                    'worktree /repo\n'
                    'branch refs/heads/dev\n'
                    '\n'
                    'worktree /repo-task\n'
                    'branch refs/heads/task/active\n'
                ),
            )
        if command_list == ['git', 'branch', '--merged']:
            return TestNamespace(
                returncode=0,
                stdout='  master\n+ dev\n* task/active\n  topic/merged\n',
            )
        if command_list == ['git', 'branch', '-d', 'topic/merged']:
            return TestNamespace(returncode=0, stdout='')
        return TestNamespace(returncode=1, stderr='unexpected command')

    monkeypatch.setattr(branch_cleanup, 'run_command', _run_command)

    assert branch_cleanup.run_branch_cleanup(tmp_path, quiet=True) == 0
    assert ['git', 'branch', '-d', '+ dev'] not in commands
    assert ['git', 'branch', '-d', 'dev'] not in commands
    assert ['git', 'branch', '-d', 'task/active'] not in commands
    assert commands[-1] == ['git', 'branch', '-d', 'topic/merged']
