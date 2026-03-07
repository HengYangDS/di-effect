"""Tests for scripts.maintenance.install_local_scheduler_startup."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from di_effect_tooling.cli.runtime import typer
from scripts.maintenance import install_local_scheduler_startup as startup

# ============================================================================
# Tests
# ============================================================================


def test_resolve_mode_rejects_multiple_flags():
    args = SimpleNamespace(check=True, apply=True, remove=False)
    with pytest.raises(typer.BadParameter):
        startup._resolve_mode(args)  # noqa: SLF001


def test_build_scheduler_argv_splits_args():
    argv = startup._build_scheduler_argv(  # noqa: SLF001
        python_executable='python',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        scheduler_args='--profile daily --cycle-phase full --verify-mode fast',
    )
    assert argv[:3] == ['python', '-m', 'scripts.maintenance.run_local_scheduler']
    assert '--profile' in argv
    assert 'daily' in argv


def test_build_windows_wrapper_payload_contains_logs(tmp_path: Path):
    payload = startup._build_windows_wrapper_payload(  # noqa: SLF001
        root=tmp_path,
        scheduler_argv=[
            'python',
            '-m',
            'scripts.maintenance.run_local_scheduler',
            '--profile',
            'daily',
        ],
        stdout_log=tmp_path / 'var' / 'logs' / 'out.log',
        stderr_log=tmp_path / 'var' / 'logs' / 'err.log',
    )
    assert 'run_local_scheduler' in payload
    assert '1>>' in payload
    assert '2>>' in payload


def test_build_systemd_unit_payload_contains_execstart(tmp_path: Path):
    payload = startup._build_systemd_unit_payload(  # noqa: SLF001
        root=tmp_path,
        scheduler_argv=['/usr/bin/python3', '-m', 'scripts.maintenance.run_local_scheduler'],
    )
    assert '[Service]' in payload
    assert 'WorkingDirectory={0}'.format(tmp_path) in payload
    assert 'ExecStart=/usr/bin/python3 -m scripts.maintenance.run_local_scheduler' in payload


def test_build_launchd_plist_payload_contains_label_and_args():
    payload = startup._build_launchd_plist_payload(  # noqa: SLF001
        label='com.di_effect.local_scheduler',
        scheduler_argv=['/usr/bin/python3', '-m', 'scripts.maintenance.run_local_scheduler'],
    )
    assert '<key>Label</key>' in payload
    assert 'com.di_effect.local_scheduler' in payload
    assert '<key>ProgramArguments</key>' in payload


def test_run_windows_plan_does_not_execute_commands(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(startup, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(startup, '_detect_platform', lambda: 'windows')
    monkeypatch.setattr(
        startup,
        '_exec_command',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected command')),
    )
    args = SimpleNamespace(
        apply=False,
        check=False,
        remove=False,
        platform='windows',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        scheduler_args='--profile daily --cycle-phase full --verify-mode fast',
        python_executable='python',
        windows_task_name='di-effect-local-scheduler',
        windows_wrapper_path='var/tools/autonomy/startup/run_local_scheduler.cmd',
        windows_stdout_log='var/tools/autonomy/logs/scheduler.stdout.log',
        windows_stderr_log='var/tools/autonomy/logs/scheduler.stderr.log',
        systemd_unit_path='~/.config/systemd/user/di-effect-local-scheduler.service',
        launchd_plist_path='~/Library/LaunchAgents/com.di_effect.local_scheduler.plist',
        launchd_label='com.di_effect.local_scheduler',
        report_path='var/artifacts/autonomy/local_scheduler_startup.json',
    )
    code = startup._run(args)  # noqa: SLF001
    assert code == 0


def test_run_windows_apply_is_blocked_by_policy(monkeypatch, tmp_path: Path):
    commands = []

    def _fake_exec(command, *, cwd):  # noqa: ANN001
        commands.append(list(command))
        return {'command': list(command), 'exit_code': 0, 'stdout': 'ok', 'stderr': ''}

    monkeypatch.setattr(startup, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(startup, '_detect_platform', lambda: 'windows')
    monkeypatch.setattr(startup, '_exec_command', _fake_exec)
    args = SimpleNamespace(
        apply=True,
        check=False,
        remove=False,
        platform='windows',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        scheduler_args='--profile daily --cycle-phase full --verify-mode fast',
        python_executable='python',
        windows_task_name='di-effect-local-scheduler',
        windows_wrapper_path='var/tools/autonomy/startup/run_local_scheduler.cmd',
        windows_stdout_log='var/tools/autonomy/logs/scheduler.stdout.log',
        windows_stderr_log='var/tools/autonomy/logs/scheduler.stderr.log',
        systemd_unit_path='~/.config/systemd/user/di-effect-local-scheduler.service',
        launchd_plist_path='~/Library/LaunchAgents/com.di_effect.local_scheduler.plist',
        launchd_label='com.di_effect.local_scheduler',
        report_path='var/artifacts/autonomy/local_scheduler_startup.json',
    )
    code = startup._run(args)  # noqa: SLF001
    assert code == 1
    assert commands == []
    report = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'local_scheduler_startup.json'
    payload = json.loads(report.read_text(encoding='utf-8'))
    assert payload['records'][0]['action'] == 'startup_apply_blocked'


def test_run_rejects_cross_platform_execution(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(startup, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(startup, '_detect_platform', lambda: 'windows')
    args = SimpleNamespace(
        apply=True,
        check=False,
        remove=False,
        platform='linux',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        scheduler_args='--profile daily --cycle-phase full --verify-mode fast',
        python_executable='python',
        windows_task_name='di-effect-local-scheduler',
        windows_wrapper_path='var/tools/autonomy/startup/run_local_scheduler.cmd',
        windows_stdout_log='var/tools/autonomy/logs/scheduler.stdout.log',
        windows_stderr_log='var/tools/autonomy/logs/scheduler.stderr.log',
        systemd_unit_path='~/.config/systemd/user/di-effect-local-scheduler.service',
        launchd_plist_path='~/Library/LaunchAgents/com.di_effect.local_scheduler.plist',
        launchd_label='com.di_effect.local_scheduler',
        report_path='var/artifacts/autonomy/local_scheduler_startup.json',
    )
    code = startup._run(args)  # noqa: SLF001
    assert code == 1


def test_run_linux_check_in_docker_gate_skips_systemctl_requirement(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(startup, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(startup, '_detect_platform', lambda: 'linux')
    monkeypatch.setattr(startup, '_command_available', lambda _cmd: False)
    monkeypatch.setattr(startup, '_running_in_docker_gate', lambda: True)
    args = SimpleNamespace(
        apply=False,
        check=True,
        remove=False,
        platform='linux',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        scheduler_args='--profile daily --cycle-phase full --verify-mode fast',
        python_executable='python',
        windows_task_name='di-effect-local-scheduler',
        windows_wrapper_path='var/tools/autonomy/startup/run_local_scheduler.cmd',
        windows_stdout_log='var/tools/autonomy/logs/scheduler.stdout.log',
        windows_stderr_log='var/tools/autonomy/logs/scheduler.stderr.log',
        systemd_unit_path='~/.config/systemd/user/di-effect-local-scheduler.service',
        launchd_plist_path='~/Library/LaunchAgents/com.di_effect.local_scheduler.plist',
        launchd_label='com.di_effect.local_scheduler',
        report_path='var/artifacts/autonomy/local_scheduler_startup.json',
    )
    code = startup._run(args)  # noqa: SLF001
    assert code == 0
    report = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'local_scheduler_startup.json'
    payload = json.loads(report.read_text(encoding='utf-8'))
    assert payload['ok'] is True
    assert payload['records'][0]['action'] == 'linux_systemctl_unavailable'
    assert payload['records'][0]['not_applicable'] is True


def test_run_linux_check_outside_container_fails_when_systemctl_missing(
    monkeypatch, tmp_path: Path
):
    monkeypatch.setattr(startup, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(startup, '_detect_platform', lambda: 'linux')
    monkeypatch.setattr(startup, '_command_available', lambda _cmd: False)
    monkeypatch.setattr(startup, '_running_in_docker_gate', lambda: False)
    args = SimpleNamespace(
        apply=False,
        check=True,
        remove=False,
        platform='linux',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        scheduler_args='--profile daily --cycle-phase full --verify-mode fast',
        python_executable='python',
        windows_task_name='di-effect-local-scheduler',
        windows_wrapper_path='var/tools/autonomy/startup/run_local_scheduler.cmd',
        windows_stdout_log='var/tools/autonomy/logs/scheduler.stdout.log',
        windows_stderr_log='var/tools/autonomy/logs/scheduler.stderr.log',
        systemd_unit_path='~/.config/systemd/user/di-effect-local-scheduler.service',
        launchd_plist_path='~/Library/LaunchAgents/com.di_effect.local_scheduler.plist',
        launchd_label='com.di_effect.local_scheduler',
        report_path='var/artifacts/autonomy/local_scheduler_startup.json',
    )
    code = startup._run(args)  # noqa: SLF001
    assert code == 1
