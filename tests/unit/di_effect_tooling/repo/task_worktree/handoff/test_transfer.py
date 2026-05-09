"""Tests for ``di_effect_tooling.repo.task_worktree.handoff.transfer``."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree.handoff.transfer as module
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_git_apply_streams_patch_bytes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls = {}

    def _fake_run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001
        calls['command'] = list(command)
        calls['kwargs'] = dict(kwargs)
        return command_result(stdout=b'', stderr=b'')

    monkeypatch.setattr(module.shutil, 'which', lambda _name: '/usr/bin/git')
    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    module.git_apply(tmp_path, 'alpha\nbeta\n')

    assert Path(calls['command'][0]).name.lower().startswith('git')
    assert calls['command'][1:] == [
        'apply',
        '--3way',
        '--allow-empty',
        '--whitespace=nowarn',
        '-',
    ]
    assert calls['kwargs']['cwd'] == tmp_path
    assert calls['kwargs']['input'] == b'alpha\nbeta\n'
    assert calls['kwargs']['capture_output'] is True
    assert calls['kwargs']['text'] is False
    assert 'env' not in calls['kwargs']
