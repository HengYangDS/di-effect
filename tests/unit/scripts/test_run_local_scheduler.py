"""Tests for scripts.maintenance.run_local_scheduler."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from datetime import datetime
from datetime import timedelta
from datetime import timezone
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


def test_acquire_lock_reaps_stale_when_owner_pid_is_dead(tmp_path: Path):
    lock_path = tmp_path / 'var' / 'tools' / 'autonomy' / 'locks' / 'stale.lock'
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text(
        json.dumps({'pid': 99999999, 'acquired_at': '2000-01-01T00:00:00Z'}, ensure_ascii=True)
        + '\n',
        encoding='utf-8',
    )
    fd = scheduler._acquire_lock(lock_path, stale_after_seconds=1)  # noqa: SLF001
    assert fd is not None
    payload = json.loads(lock_path.read_text(encoding='utf-8'))
    assert int(payload['pid']) == os.getpid()
    scheduler._release_lock(lock_path, int(fd))  # noqa: SLF001


def test_acquire_lock_records_runtime_scope(tmp_path: Path):
    lock_path = tmp_path / 'var' / 'tools' / 'autonomy' / 'locks' / 'scoped.lock'
    fd = scheduler._acquire_lock(lock_path, runtime_scope='docker')  # noqa: SLF001
    assert fd is not None
    payload = json.loads(lock_path.read_text(encoding='utf-8'))
    assert str(payload.get('runtime_scope')) == 'docker'
    scheduler._release_lock(lock_path, int(fd))  # noqa: SLF001


def test_acquire_lock_does_not_reap_foreign_scope(tmp_path: Path):
    lock_path = tmp_path / 'var' / 'tools' / 'autonomy' / 'locks' / 'foreign.lock'
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text(
        json.dumps(
            {
                'pid': 99999999,
                'acquired_at': '2000-01-01T00:00:00Z',
                'runtime_scope': 'docker',
            },
            ensure_ascii=True,
        )
        + '\n',
        encoding='utf-8',
    )
    fd = scheduler._acquire_lock(  # noqa: SLF001
        lock_path,
        stale_after_seconds=1,
        runtime_scope='host',
    )
    assert fd is None
    assert lock_path.exists()


def test_acquire_lock_reaps_stale_pid_reuse_even_when_age_not_stale(tmp_path: Path):
    lock_path = tmp_path / 'var' / 'tools' / 'autonomy' / 'locks' / 'pid-reuse.lock'
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text(
        json.dumps(
            {
                'pid': os.getpid(),
                'acquired_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                'runtime_scope': 'host',
            },
            ensure_ascii=True,
        )
        + '\n',
        encoding='utf-8',
    )
    fd = scheduler._acquire_lock(  # noqa: SLF001
        lock_path,
        stale_after_seconds=999999,
        runtime_scope='host',
    )
    assert fd is not None
    payload = json.loads(lock_path.read_text(encoding='utf-8'))
    assert int(payload['pid']) == os.getpid()
    scheduler._release_lock(lock_path, int(fd))  # noqa: SLF001


def test_acquire_lock_reaps_non_scheduler_live_owner_without_age_gate(monkeypatch, tmp_path: Path):
    lock_path = tmp_path / 'var' / 'tools' / 'autonomy' / 'locks' / 'nonscheduler.lock'
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text(
        json.dumps(
            {
                'pid': 424242,
                'acquired_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                'runtime_scope': 'host',
            },
            ensure_ascii=True,
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(scheduler, '_pid_is_alive', lambda _pid: True)
    monkeypatch.setattr(scheduler, '_pid_matches_scheduler_process', lambda _pid: False)
    fd = scheduler._acquire_lock(  # noqa: SLF001
        lock_path,
        stale_after_seconds=999999,
        runtime_scope='host',
    )
    assert fd is not None
    payload = json.loads(lock_path.read_text(encoding='utf-8'))
    assert int(payload['pid']) == os.getpid()
    scheduler._release_lock(lock_path, int(fd))  # noqa: SLF001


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
        temporal_shadow_report_path=tmp_path / 'var' / 'artifacts' / 'autonomy' / 'shadow.jsonl',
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
        max_consecutive_failures=4,
        cooldown_minutes=30,
        lock_stale_minutes=30,
        lock_path='var/tools/autonomy/locks/local_scheduler.lock',
        stop_signal_path='var/tools/autonomy/locks/local_scheduler.stop',
        heartbeat_path='var/artifacts/autonomy/heartbeat.json',
        scheduler_report_path='var/artifacts/autonomy/scheduler_runs.jsonl',
        scheduler_state_path='var/artifacts/autonomy/scheduler_state.json',
        jobstore_path='var/tools/autonomy/scheduler/jobs.sqlite',
        cycle_command_module='scripts.maintenance.run_single_agent_orchestrator',
    )
    code = scheduler._run(args)  # noqa: SLF001
    assert code == 2


def test_update_health_opens_circuit_after_threshold():
    health = {
        'consecutive_failures': 1,
        'circuit_open_until': None,
        'last_failure_at': None,
        'last_failure_job': None,
        'max_consecutive_failures': 2,
        'cooldown_minutes': 5,
    }
    scheduler._update_health(  # noqa: SLF001
        health=health,
        result={'name': 'job_a', 'exit_code': 1},
    )
    assert int(health['consecutive_failures']) == 2
    assert isinstance(health['circuit_open_until'], str)
    assert str(health['last_failure_job']) == 'job_a'


def test_health_allows_run_respects_circuit_window():
    future = (datetime.now(timezone.utc) + timedelta(minutes=2)).strftime('%Y-%m-%dT%H:%M:%SZ')
    health = {'circuit_open_until': future}
    assert not scheduler._health_allows_run(health)  # noqa: SLF001
    health['circuit_open_until'] = (datetime.now(timezone.utc) - timedelta(minutes=2)).strftime(
        '%Y-%m-%dT%H:%M:%SZ'
    )
    assert scheduler._health_allows_run(health)  # noqa: SLF001


def test_scheduler_learning_job_runs_memory_maintenance(monkeypatch, tmp_path: Path):
    scheduled_jobs = []
    captured = []

    class _FakeScheduler:
        def __init__(self, **_kwargs):
            self.jobs = []

        def add_job(self, func, **_kwargs):  # noqa: ANN001
            self.jobs.append(func)
            scheduled_jobs.append(func)

        def start(self):
            for job in self.jobs:
                job()
            raise KeyboardInterrupt

    monkeypatch.setattr(
        scheduler,
        '_load_apscheduler',
        lambda: (_FakeScheduler, lambda **_kwargs: object(), None),
    )

    def _fake_run_job_command(*, root: Path, name: str, command, report_path: Path):  # noqa: ANN001
        assert root == tmp_path
        _ = report_path
        captured.append({'name': name, 'command': list(command)})
        return {'name': name, 'command': list(command), 'exit_code': 0}

    monkeypatch.setattr(scheduler, '_run_job_command', _fake_run_job_command)

    args = SimpleNamespace(
        interval_minutes=10,
        heartbeat_seconds=30,
        enable_dirty_poll=False,
        dirty_poll_minutes=5,
        enable_learning=True,
        learning_minutes=60,
        max_consecutive_failures=3,
        cooldown_minutes=5,
        cycle_command_module='scripts.maintenance.run_single_agent_orchestrator',
        cycle_phase='full',
        cycle_dry_run=True,
        profile='daily',
        verify_mode='fast',
    )
    exit_code = scheduler._run_scheduler_loop(  # noqa: SLF001
        root=tmp_path,
        args=args,
        stop_signal_path=tmp_path / 'stop.signal',
        heartbeat_path=tmp_path / 'heartbeat.json',
        report_path=tmp_path / 'report.jsonl',
        state_path=tmp_path / 'state.json',
        jobstore_path=tmp_path / 'jobs.sqlite',
        temporal_shadow_report_path=tmp_path / 'shadow.jsonl',
    )
    assert exit_code == 0
    assert scheduled_jobs
    assert all('<locals>' not in job.__qualname__ for job in scheduled_jobs)
    assert any(item['name'] == 'learning_memory_maintenance' for item in captured)


def test_should_dispatch_temporal_shadow_uses_enabled_job_set():
    args = SimpleNamespace(
        temporal_shadow_enabled=True,
        temporal_shadow_jobs='dirty_poll,learning_tune',
    )
    assert scheduler._should_dispatch_temporal_shadow(args=args, job_name='dirty_poll')  # noqa: SLF001
    assert not scheduler._should_dispatch_temporal_shadow(  # noqa: SLF001
        args=args,
        job_name='single_agent_cycle',
    )


def test_submit_temporal_shadow_workflow_handles_missing_temporalio(monkeypatch):
    def _raise_import(coro):  # noqa: ANN001
        coro.close()
        raise ImportError('temporalio missing')

    monkeypatch.setattr(scheduler, '_run_async', _raise_import)
    payload = scheduler._submit_temporal_shadow_workflow(  # noqa: SLF001
        address='host.docker.internal:7233',
        namespace='default',
        task_queue='di-effect-shadow',
        job_name='dirty_poll',
        command=['python', '-m', 'scripts.maintenance.run_autonomous_if_dirty', '--once'],
        execution_timeout_seconds=300,
        start_timeout_seconds=5,
        source_status='success',
    )
    assert payload['submitted'] is False
    assert payload['reason'] == 'temporalio_unavailable'


def test_rewrite_temporal_shadow_command_adds_dry_run_for_dirty_poll():
    command, rewrites = scheduler._rewrite_temporal_shadow_command(  # noqa: SLF001
        job_name='dirty_poll',
        command=[
            'python',
            '-m',
            'scripts.maintenance.run_autonomous_if_dirty',
            '--once',
        ],
        read_only=True,
    )
    assert '--dry-run' in command
    assert 'append:--dry-run' in rewrites


def test_rewrite_temporal_shadow_command_can_disable_read_only():
    original = [
        'python',
        '-m',
        'scripts.maintenance.run_autonomous_if_dirty',
        '--once',
    ]
    command, rewrites = scheduler._rewrite_temporal_shadow_command(  # noqa: SLF001
        job_name='dirty_poll',
        command=original,
        read_only=False,
    )
    assert command == original
    assert rewrites == []


def test_rewrite_temporal_shadow_command_sets_shadow_output_for_learning_tune():
    command, rewrites = scheduler._rewrite_temporal_shadow_command(  # noqa: SLF001
        job_name='learning_tune',
        command=[
            'python',
            '-m',
            'scripts.maintenance.tune_skill_opportunity_weights',
            '--profile',
            'unattended',
        ],
        read_only=True,
    )
    assert '--output-json' in command
    assert 'var/artifacts/skills/opportunity_weights.shadow.json' in command
    assert 'append:--output-json' in rewrites


def test_guarded_runtime_run_offloads_temporal_primary_and_skips_local_execution(
    monkeypatch, tmp_path: Path
):
    report_path = tmp_path / 'scheduler_runs.jsonl'
    state_path = tmp_path / 'scheduler_state.json'
    shadow_path = tmp_path / 'temporal_shadow_dispatch.jsonl'
    args = SimpleNamespace(
        temporal_primary_enabled=True,
        temporal_primary_jobs='dirty_poll',
        temporal_shadow_enabled=False,
        temporal_shadow_jobs='',
        temporal_shadow_read_only=True,
        temporal_shadow_address='host.docker.internal:7233',
        temporal_shadow_namespace='default',
        temporal_shadow_task_queue='di-effect-shadow',
        temporal_shadow_execution_timeout_seconds=600,
        temporal_shadow_start_timeout_seconds=5,
    )
    health = {
        'consecutive_failures': 0,
        'circuit_open_until': None,
        'last_failure_at': None,
        'last_failure_job': None,
        'max_consecutive_failures': 3,
        'cooldown_minutes': 5,
    }
    scheduler._set_scheduler_runtime(  # noqa: SLF001
        root=tmp_path,
        args=args,
        stop_signal_path=tmp_path / 'stop.signal',
        heartbeat_path=tmp_path / 'heartbeat.json',
        report_path=report_path,
        state_path=state_path,
        health=health,
        control={'stop_requested': False},
        scheduler=None,
        temporal_shadow_report_path=shadow_path,
    )
    monkeypatch.setattr(
        scheduler,
        '_run_job_command',
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError('local execution should be skipped')),
    )
    monkeypatch.setattr(
        scheduler,
        '_submit_temporal_shadow_workflow',
        lambda **_kwargs: {'submitted': True, 'workflow_id': 'wf-primary-1'},
    )
    result = scheduler._guarded_runtime_run(  # noqa: SLF001
        name='dirty_poll',
        command=['python', '-m', 'scripts.maintenance.run_autonomous_if_dirty', '--once'],
    )
    scheduler._clear_scheduler_runtime()  # noqa: SLF001
    assert result['status'] == 'offloaded_temporal_primary'
    assert int(result['exit_code']) == 0
    rows = [json.loads(line) for line in report_path.read_text(encoding='utf-8').splitlines() if line]
    assert rows[0]['status'] == 'offloaded_temporal_primary'
