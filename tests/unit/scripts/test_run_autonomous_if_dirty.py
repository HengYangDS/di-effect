"""Tests for scripts.maintenance.run_autonomous_if_dirty."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest
from di_effect_tooling.cli.runtime import typer

from scripts.maintenance import run_autonomous_if_dirty as poller

# ============================================================================
# Tests
# ============================================================================


def test_validate_args_rejects_invalid_profile():
    args = SimpleNamespace(profile='invalid', max_cycles=0, max_triggers=0, interval=60)
    with pytest.raises(typer.BadParameter):
        poller._validate_args(args)  # noqa: SLF001


def test_build_autonomous_command_includes_commit_flags():
    args = SimpleNamespace(
        profile='daily',
        commit_message='chore: test',
        commit_retries=3,
        commit_no_verify_fallback=True,
        continue_on_failure=False,
    )
    command = poller._build_autonomous_command(  # noqa: SLF001
        args=args,
        evidence_tag='auto_poll_1',
    )
    assert '--commit' in command
    assert '--commit-message' in command
    assert 'chore: test' in command
    assert '--commit-retries' in command
    assert '3' in command
    assert '--commit-no-verify-fallback' in command
    assert '--evidence-tag' in command
    assert 'auto_poll_1' in command


def test_run_once_clean_tree_skips_autonomous(monkeypatch, tmp_path: Path):
    commands = []

    def _fake_run_command(command, **_kwargs):  # noqa: ANN001
        commands.append(list(command))
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(poller, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(poller, '_git_status_lines', lambda _root: [])
    monkeypatch.setattr(poller, 'run_command', _fake_run_command)

    args = SimpleNamespace(
        interval=1,
        max_cycles=0,
        max_triggers=0,
        once=True,
        profile='daily',
        commit_message='chore: test',
        commit_retries=2,
        commit_no_verify_fallback=True,
        continue_on_failure=False,
        evidence_tag_prefix='auto_poll',
        dry_run=False,
    )
    code = poller._run(args)  # noqa: SLF001
    assert code == 0
    assert commands == []


def test_run_once_dirty_tree_triggers_autonomous(monkeypatch, tmp_path: Path):
    commands = []

    def _fake_run_command(command, **_kwargs):  # noqa: ANN001
        commands.append(list(command))
        return SimpleNamespace(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(poller, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(poller, '_git_status_lines', lambda _root: [' M scripts/a.py'])
    monkeypatch.setattr(poller, 'run_command', _fake_run_command)

    args = SimpleNamespace(
        interval=1,
        max_cycles=0,
        max_triggers=0,
        once=True,
        profile='daily',
        commit_message='chore: test',
        commit_retries=2,
        commit_no_verify_fallback=True,
        continue_on_failure=False,
        evidence_tag_prefix='auto_poll',
        dry_run=False,
    )
    code = poller._run(args)  # noqa: SLF001
    assert code == 0
    assert len(commands) == 1
    assert '--commit' in commands[0]
    assert '--commit-retries' in commands[0]
    assert '--commit-no-verify-fallback' in commands[0]


def test_run_once_dirty_tree_skips_when_manual_window_lock_active(monkeypatch, tmp_path: Path):
    commands = []
    lock_path = tmp_path / poller.MANUAL_WINDOW_LOCK_RELATIVE  # noqa: SLF001
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text('owner=human\n', encoding='utf-8')

    def _fake_run_command(command, **_kwargs):  # noqa: ANN001
        commands.append(list(command))
        return SimpleNamespace(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(poller, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(poller, '_git_status_lines', lambda _root: [' M scripts/a.py'])
    monkeypatch.setattr(poller, 'run_command', _fake_run_command)

    args = SimpleNamespace(
        interval=1,
        max_cycles=0,
        max_triggers=0,
        once=True,
        profile='daily',
        commit_message='chore: test',
        commit_retries=2,
        commit_no_verify_fallback=True,
        continue_on_failure=False,
        evidence_tag_prefix='auto_poll',
        dry_run=False,
    )
    code = poller._run(args)  # noqa: SLF001
    assert code == 0
    assert commands == []


def test_run_once_dirty_tree_skips_when_pre_push_guard_active(monkeypatch, tmp_path: Path):
    commands = []
    guard_path = tmp_path / poller.PRE_PUSH_GUARD_RELATIVE  # noqa: SLF001
    guard_path.parent.mkdir(parents=True, exist_ok=True)
    guard_path.write_text('pid=1\n', encoding='utf-8')

    def _fake_run_command(command, **_kwargs):  # noqa: ANN001
        commands.append(list(command))
        return SimpleNamespace(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(poller, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(poller, '_git_status_lines', lambda _root: [' M scripts/a.py'])
    monkeypatch.setattr(poller, 'run_command', _fake_run_command)

    args = SimpleNamespace(
        interval=1,
        max_cycles=0,
        max_triggers=0,
        once=True,
        profile='daily',
        commit_message='chore: test',
        commit_retries=2,
        commit_no_verify_fallback=True,
        continue_on_failure=False,
        evidence_tag_prefix='auto_poll',
        dry_run=False,
    )
    code = poller._run(args)  # noqa: SLF001
    assert code == 0
    assert commands == []


def test_run_once_dirty_tree_skips_when_git_ops_guard_active(monkeypatch, tmp_path: Path):
    commands = []
    guard_path = tmp_path / poller.GIT_OPS_GUARD_RELATIVE  # noqa: SLF001
    guard_path.parent.mkdir(parents=True, exist_ok=True)
    guard_path.write_text('pid=1\n', encoding='utf-8')

    def _fake_run_command(command, **_kwargs):  # noqa: ANN001
        commands.append(list(command))
        return SimpleNamespace(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(poller, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(poller, '_git_status_lines', lambda _root: [' M scripts/a.py'])
    monkeypatch.setattr(poller, 'run_command', _fake_run_command)

    args = SimpleNamespace(
        interval=1,
        max_cycles=0,
        max_triggers=0,
        once=True,
        profile='daily',
        commit_message='chore: test',
        commit_retries=2,
        commit_no_verify_fallback=True,
        continue_on_failure=False,
        evidence_tag_prefix='auto_poll',
        dry_run=False,
    )
    code = poller._run(args)  # noqa: SLF001
    assert code == 0
    assert commands == []


def test_run_propagates_autonomous_failure(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(poller, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(poller, '_git_status_lines', lambda _root: [' M scripts/a.py'])
    monkeypatch.setattr(
        poller,
        'run_command',
        lambda _command, **_kwargs: SimpleNamespace(returncode=7, stdout='', stderr='failed'),
    )

    args = SimpleNamespace(
        interval=1,
        max_cycles=0,
        max_triggers=0,
        once=True,
        profile='daily',
        commit_message='chore: test',
        commit_retries=2,
        commit_no_verify_fallback=True,
        continue_on_failure=False,
        evidence_tag_prefix='auto_poll',
        dry_run=False,
    )
    code = poller._run(args)  # noqa: SLF001
    assert code == 7


def test_run_respects_max_cycles(monkeypatch, tmp_path: Path):
    sleeps = []
    calls = {'count': 0}

    def _fake_status(_root):  # noqa: ANN001
        calls['count'] += 1
        return []

    monkeypatch.setattr(poller, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(poller, '_git_status_lines', _fake_status)

    def _fake_sleep(seconds):  # noqa: ANN001
        sleeps.append(seconds)

    monkeypatch.setattr(poller.time, 'sleep', _fake_sleep)

    args = SimpleNamespace(
        interval=3,
        max_cycles=2,
        max_triggers=0,
        once=False,
        profile='daily',
        commit_message='chore: test',
        commit_retries=2,
        commit_no_verify_fallback=True,
        continue_on_failure=False,
        evidence_tag_prefix='auto_poll',
        dry_run=False,
    )
    code = poller._run(args)  # noqa: SLF001
    assert code == 0
    assert calls['count'] == 2
    assert sleeps == [3]
