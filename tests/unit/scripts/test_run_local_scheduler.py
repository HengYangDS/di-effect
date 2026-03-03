"""Tests for scripts.maintenance.run_local_scheduler."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import run_local_scheduler as scheduler

# ============================================================================
# Tests
# ============================================================================


def test_build_cycle_command_contains_profile_and_verify_mode():
    args = SimpleNamespace(
        cycle_command_module='scripts.maintenance.run_single_agent_orchestrator',
        cycle_phase='full',
        cycle_dry_run=False,
        profile='weekly',
        verify_mode='full',
    )
    command = scheduler._build_cycle_command(args)  # noqa: SLF001
    assert '-m' in command
    assert 'scripts.maintenance.run_single_agent_orchestrator' in command
    assert '--profile' in command
    assert 'weekly' in command
    assert '--verify-mode' in command
    assert 'full' in command


def test_build_cycle_command_can_forward_dry_run_and_phase():
    args = SimpleNamespace(
        cycle_command_module='scripts.maintenance.run_single_agent_orchestrator',
        cycle_phase='scout',
        cycle_dry_run=True,
        profile='daily',
        verify_mode='fast',
    )
    command = scheduler._build_cycle_command(args)  # noqa: SLF001
    assert '--phase' in command
    assert 'scout' in command
    assert '--dry-run' in command


def test_acquire_lock_rejects_second_holder(tmp_path: Path):
    lock_path = tmp_path / 'var' / 'tools' / 'autonomy' / 'locks' / 'x.lock'
    fd = scheduler._acquire_lock(lock_path)  # noqa: SLF001
    assert fd is not None
    second = scheduler._acquire_lock(lock_path)  # noqa: SLF001
    assert second is None
    scheduler._release_lock(lock_path, int(fd))  # noqa: SLF001
    assert not lock_path.exists()


def test_run_cycle_once_writes_report(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        scheduler,
        'run_command',
        lambda *_args, **_kwargs: SimpleNamespace(returncode=0, stdout='ok', stderr=''),
    )
    args = SimpleNamespace(
        cycle_command_module='scripts.maintenance.run_single_agent_orchestrator',
        cycle_phase='full',
        cycle_dry_run=False,
        profile='daily',
        verify_mode='fast',
    )
    report_path = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'scheduler_runs.jsonl'
    heartbeat_path = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'heartbeat.json'
    code = scheduler._run_cycle_once(  # noqa: SLF001
        root=tmp_path,
        args=args,
        report_path=report_path,
        heartbeat_path=heartbeat_path,
    )
    assert code == 0
    assert report_path.exists()
    rows = [
        json.loads(line) for line in report_path.read_text(encoding='utf-8').splitlines() if line
    ]
    assert rows[0]['name'] == 'single_agent_cycle_once'
    heartbeat = json.loads(heartbeat_path.read_text(encoding='utf-8'))
    assert heartbeat['status'] == 'once_complete'


def test_run_returns_error_when_apscheduler_missing(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(scheduler, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        scheduler,
        '_load_apscheduler',
        lambda: (None, None, 'missing apscheduler'),
    )
    monkeypatch.setattr(
        scheduler,
        'run_command',
        lambda *_args, **_kwargs: SimpleNamespace(returncode=0, stdout='', stderr=''),
    )
    args = SimpleNamespace(
        profile='daily',
        cycle_phase='full',
        cycle_dry_run=False,
        verify_mode='fast',
        interval_minutes=10,
        heartbeat_seconds=60,
        once=False,
        enable_dirty_poll=True,
        dirty_poll_minutes=5,
        enable_learning=False,
        learning_minutes=120,
        lock_path='var/tools/autonomy/locks/local_scheduler.lock',
        heartbeat_path='var/artifacts/autonomy/heartbeat.json',
        scheduler_report_path='var/artifacts/autonomy/scheduler_runs.jsonl',
        scheduler_state_path='var/artifacts/autonomy/scheduler_state.json',
        jobstore_path='var/tools/autonomy/scheduler/jobs.sqlite',
        cycle_command_module='scripts.maintenance.run_single_agent_orchestrator',
    )
    code = scheduler._run(args)  # noqa: SLF001
    assert code == 2
