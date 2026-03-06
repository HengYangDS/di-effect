"""Tests for scripts.maintenance.schedule_autonomous_evolve."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest
from di_effect_tooling.cli.runtime import typer

from scripts.maintenance import schedule_autonomous_evolve as schedule

# ============================================================================
# Tests
# ============================================================================


def _task_kwargs(**overrides):  # noqa: ANN001
    kwargs = {
        'prefix': 'di-effect-autonomous',
        'daily_time': '09:00',
        'weekly_day': 'SUN',
        'weekly_time': '10:00',
        'include_poll': False,
        'poll_every_minutes': 15,
        'poll_start_time': '00:00',
        'poll_profile': 'daily',
        'poll_commit_retries': 2,
        'poll_no_verify_fallback': True,
        'poll_continue_on_failure': True,
    }
    kwargs.update(overrides)
    return kwargs


def test_normalize_time_accepts_valid_value():
    assert schedule._normalize_time('09:30', option='daily-time') == '09:30'  # noqa: SLF001


def test_normalize_time_rejects_invalid_value():
    with pytest.raises(typer.BadParameter):
        schedule._normalize_time('25:00', option='daily-time')  # noqa: SLF001


def test_build_tasks_creates_daily_and_weekly_entries():
    tasks = schedule._build_tasks(**_task_kwargs())  # noqa: SLF001
    assert tasks[0]['name'] == 'di-effect-autonomous-daily'
    assert tasks[0]['schedule'] == 'DAILY'
    assert tasks[1]['name'] == 'di-effect-autonomous-weekly'
    assert tasks[1]['schedule'] == 'WEEKLY'
    assert tasks[1]['day'] == 'SUN'


def test_build_tasks_can_include_poll_entry():
    tasks = schedule._build_tasks(  # noqa: SLF001
        **_task_kwargs(
            include_poll=True,
            poll_every_minutes=7,
            poll_start_time='08:00',
            poll_profile='full',
            poll_commit_retries=4,
            poll_no_verify_fallback=False,
            poll_continue_on_failure=False,
        )
    )
    poll_task = tasks[2]
    assert poll_task['name'] == 'di-effect-autonomous-poll'
    assert poll_task['schedule'] == 'MINUTE'
    assert poll_task['modifier'] == '7'
    assert poll_task['runner'] == 'poll'
    assert poll_task['profile'] == 'full'
    assert poll_task['commit_retries'] == '4'
    assert poll_task['commit_no_verify_fallback'] == '0'
    assert poll_task['continue_on_failure'] == '0'


def test_build_create_command_contains_weekly_day(tmp_path: Path):
    task = {
        'name': 'di-effect-autonomous-weekly',
        'schedule': 'WEEKLY',
        'day': 'SUN',
        'time': '10:00',
        'profile': 'weekly',
        'evidence_tag': 'auto_weekly',
    }
    command = schedule._build_create_command(  # noqa: SLF001
        task=task,
        wrapper_path=tmp_path / 'var' / 'tasks' / 'di-effect-autonomous-weekly.cmd',
    )
    assert '/Create' in command
    assert '/D' in command
    assert 'SUN' in command
    assert any('di-effect-autonomous-weekly.cmd' in str(part) for part in command)


def test_build_create_command_contains_minute_modifier(tmp_path: Path):
    task = {
        'name': 'di-effect-autonomous-poll',
        'schedule': 'MINUTE',
        'modifier': '5',
        'time': '00:00',
        'runner': 'poll',
        'profile': 'daily',
        'evidence_tag': 'auto_poll',
        'commit_retries': '2',
        'commit_no_verify_fallback': '1',
        'continue_on_failure': '1',
    }
    command = schedule._build_create_command(  # noqa: SLF001
        task=task,
        wrapper_path=tmp_path / 'var' / 'tasks' / 'di-effect-autonomous-poll.cmd',
    )
    assert '/SC' in command
    assert 'MINUTE' in command
    assert '/MO' in command
    assert '5' in command


def test_build_wrapper_payload_uses_poll_runner(tmp_path: Path):
    task = {
        'name': 'di-effect-autonomous-poll',
        'schedule': 'MINUTE',
        'modifier': '5',
        'time': '00:00',
        'runner': 'poll',
        'profile': 'daily',
        'evidence_tag': 'auto_poll',
        'commit_retries': '3',
        'commit_no_verify_fallback': '1',
        'continue_on_failure': '1',
    }
    payload = schedule._build_wrapper_payload(  # noqa: SLF001
        root=tmp_path,
        python_path='C:/Python/python.exe',
        task=task,
        log_path=tmp_path / 'var' / 'logs' / 'poll.log',
    )
    assert 'scripts.maintenance.run_autonomous_if_dirty' in payload
    assert '--once' in payload
    assert '--commit-retries 3' in payload
    assert '--commit-no-verify-fallback' in payload
    assert '--continue-on-failure' in payload


def test_run_plan_mode_does_not_execute_schtasks(monkeypatch, tmp_path: Path):
    called = {'value': False}

    def _fake_run_schtasks(_command):  # noqa: ANN001
        called['value'] = True
        raise AssertionError('should not run schtasks in plan mode')

    monkeypatch.setattr(schedule, '_is_windows', lambda: True)
    monkeypatch.setattr(schedule, '_run_schtasks', _fake_run_schtasks)
    monkeypatch.setattr(schedule, 'repo_root', lambda: tmp_path)

    args = SimpleNamespace(
        apply=False,
        check=False,
        remove=False,
        task_prefix='di-effect-autonomous',
        daily_time='09:00',
        weekly_day='SUN',
        weekly_time='10:00',
        include_poll=False,
        poll_every_minutes=15,
        poll_start_time='00:00',
        poll_profile='daily',
        poll_commit_retries=2,
        poll_no_verify_fallback=True,
        poll_continue_on_failure=True,
        python_executable='C:/Python/python.exe',
        log_dir='var/logs/autonomous',
        wrapper_dir='var/tasks',
        report_json='var/artifacts/maintenance/autonomous_schedule.json',
    )
    code = schedule._run(args)  # noqa: SLF001
    assert code == 0
    assert called['value'] is False


def test_run_apply_mode_is_blocked_by_default(monkeypatch, tmp_path: Path):
    commands = []

    def _fake_run_schtasks(command):  # noqa: ANN001
        commands.append(list(command))
        return SimpleNamespace(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(schedule, '_is_windows', lambda: True)
    monkeypatch.setattr(schedule, '_run_schtasks', _fake_run_schtasks)
    monkeypatch.setattr(schedule, 'repo_root', lambda: tmp_path)

    args = SimpleNamespace(
        apply=True,
        check=False,
        remove=False,
        task_prefix='di-effect-autonomous',
        daily_time='09:00',
        weekly_day='SUN',
        weekly_time='10:00',
        include_poll=False,
        poll_every_minutes=15,
        poll_start_time='00:00',
        poll_profile='daily',
        poll_commit_retries=2,
        poll_no_verify_fallback=True,
        poll_continue_on_failure=True,
        python_executable='C:/Python/python.exe',
        log_dir='var/logs/autonomous',
        wrapper_dir='var/tasks',
        report_json='var/artifacts/maintenance/autonomous_schedule.json',
        allow_legacy_apply=False,
    )
    code = schedule._run(args)  # noqa: SLF001
    assert code == 1
    assert commands == []


def test_run_apply_mode_executes_create_when_explicitly_opted_in(monkeypatch, tmp_path: Path):
    commands = []

    def _fake_run_schtasks(command):  # noqa: ANN001
        commands.append(list(command))
        return SimpleNamespace(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(schedule, '_is_windows', lambda: True)
    monkeypatch.setattr(schedule, '_run_schtasks', _fake_run_schtasks)
    monkeypatch.setattr(schedule, 'repo_root', lambda: tmp_path)

    args = SimpleNamespace(
        apply=True,
        check=False,
        remove=False,
        task_prefix='di-effect-autonomous',
        daily_time='09:00',
        weekly_day='SUN',
        weekly_time='10:00',
        include_poll=False,
        poll_every_minutes=15,
        poll_start_time='00:00',
        poll_profile='daily',
        poll_commit_retries=2,
        poll_no_verify_fallback=True,
        poll_continue_on_failure=True,
        python_executable='C:/Python/python.exe',
        log_dir='var/logs/autonomous',
        wrapper_dir='var/tasks',
        report_json='var/artifacts/maintenance/autonomous_schedule.json',
        allow_legacy_apply=True,
    )
    code = schedule._run(args)  # noqa: SLF001
    assert code == 0
    assert len(commands) == 2
    assert all('/Create' in command for command in commands)
    assert (tmp_path / 'var' / 'tasks' / 'di-effect-autonomous-daily.cmd').exists()
    assert (tmp_path / 'var' / 'tasks' / 'di-effect-autonomous-weekly.cmd').exists()
