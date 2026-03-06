"""Tests for scripts.maintenance.manage_local_scheduler."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from pathlib import Path

from scripts.maintenance import manage_local_scheduler as manager

# ============================================================================
# Tests
# ============================================================================


def test_build_scheduler_command_splits_args():
    command = manager._build_scheduler_command(  # noqa: SLF001
        python_executable='python',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        scheduler_args='--profile daily --cycle-phase full',
    )
    assert command[:3] == ['python', '-m', 'scripts.maintenance.run_local_scheduler']
    assert '--profile' in command
    assert 'daily' in command


def test_action_start_noop_when_running(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(manager, '_scheduler_pid', lambda _path: os.getpid())
    monkeypatch.setattr(manager, '_pid_is_alive', lambda _pid: True)
    monkeypatch.setattr(manager, '_discover_scheduler_pids', lambda **_kwargs: [])
    code = manager._action_start(  # noqa: SLF001
        root=tmp_path,
        lock_path=tmp_path / 'local.lock',
        stop_signal_path=tmp_path / 'stop.signal',
        stdout_log_path=tmp_path / 'stdout.log',
        stderr_log_path=tmp_path / 'stderr.log',
        python_executable='python',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        scheduler_args='--profile daily',
        start_timeout_seconds=2,
    )
    assert code == 0


def test_action_start_spawns_when_not_running(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(manager, '_scheduler_pid', lambda _path: None)
    monkeypatch.setattr(manager, '_discover_scheduler_pids', lambda **_kwargs: [])
    monkeypatch.setattr(manager, '_spawn_detached', lambda **_kwargs: 4242)
    monkeypatch.setattr(manager, '_wait_for_running', lambda **_kwargs: True)
    code = manager._action_start(  # noqa: SLF001
        root=tmp_path,
        lock_path=tmp_path / 'local.lock',
        stop_signal_path=tmp_path / 'stop.signal',
        stdout_log_path=tmp_path / 'stdout.log',
        stderr_log_path=tmp_path / 'stderr.log',
        python_executable='python',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        scheduler_args='--profile daily',
        start_timeout_seconds=2,
    )
    assert code == 0


def test_action_stop_noop_when_not_running(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(manager, '_discover_scheduler_pids', lambda **_kwargs: [])
    code = manager._action_stop(  # noqa: SLF001
        root=tmp_path,
        lock_path=tmp_path / 'local.lock',
        stop_signal_path=tmp_path / 'stop.signal',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        graceful_timeout_seconds=2,
        force=True,
    )
    assert code == 0


def test_action_stop_force_terminates_after_graceful_timeout(monkeypatch, tmp_path: Path):
    calls = {'force': 0}
    monkeypatch.setattr(manager, '_scheduler_pid', lambda _path: 31337)
    monkeypatch.setattr(manager, '_pid_is_alive', lambda _pid: True)
    outcomes = [False, True]

    def _fake_wait_for_pid_exit(_pid: int, *, timeout_seconds: int) -> bool:  # noqa: ARG001
        return outcomes.pop(0)

    monkeypatch.setattr(manager, '_wait_for_pid_exit', _fake_wait_for_pid_exit)
    monkeypatch.setattr(manager, '_discover_scheduler_pids', lambda **_kwargs: [])

    def _fake_force(*, root: Path, pid: int) -> None:  # noqa: ARG001
        calls['force'] += 1

    monkeypatch.setattr(manager, '_force_terminate_pid', _fake_force)
    code = manager._action_stop(  # noqa: SLF001
        root=tmp_path,
        lock_path=tmp_path / 'local.lock',
        stop_signal_path=tmp_path / 'stop.signal',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        graceful_timeout_seconds=2,
        force=True,
    )
    assert code == 0
    assert calls['force'] == 1


def test_collect_status_marks_heartbeat_stale(monkeypatch, tmp_path: Path):
    lock_path = tmp_path / 'local.lock'
    stop_signal_path = tmp_path / 'stop.signal'
    heartbeat_path = tmp_path / 'heartbeat.json'
    state_path = tmp_path / 'state.json'
    lock_path.write_text(
        json.dumps({'pid': os.getpid(), 'acquired_at': '2000-01-01T00:00:00Z'}, ensure_ascii=True)
        + '\n',
        encoding='utf-8',
    )
    heartbeat_path.write_text(
        json.dumps({'updated_at': '2000-01-01T00:00:00Z'}, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )
    state_path.write_text(
        json.dumps({'status': 'running'}, ensure_ascii=True) + '\n', encoding='utf-8'
    )
    monkeypatch.setattr(manager, '_pid_is_alive', lambda _pid: True)
    monkeypatch.setattr(manager, '_discover_scheduler_pids', lambda **_kwargs: [os.getpid()])
    status = manager._collect_status(  # noqa: SLF001
        lock_path=lock_path,
        stop_signal_path=stop_signal_path,
        heartbeat_path=heartbeat_path,
        state_path=state_path,
        scheduler_module='scripts.maintenance.run_local_scheduler',
        max_heartbeat_age_seconds=60,
    )
    assert status['running'] is True
    assert status['heartbeat_stale'] is True
    assert status['healthy'] is False


def test_collect_status_marks_orphan_unhealthy(monkeypatch, tmp_path: Path):
    lock_path = tmp_path / 'local.lock'
    lock_path.write_text(
        json.dumps({'pid': 1234, 'acquired_at': '2000-01-01T00:00:00Z'}, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(manager, '_pid_is_alive', lambda _pid: True)
    monkeypatch.setattr(manager, '_discover_scheduler_pids', lambda **_kwargs: [1234, 5678])
    status = manager._collect_status(  # noqa: SLF001
        lock_path=lock_path,
        stop_signal_path=tmp_path / 'stop.signal',
        heartbeat_path=tmp_path / 'heartbeat.json',
        state_path=tmp_path / 'state.json',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        max_heartbeat_age_seconds=300,
    )
    assert status['orphan_count'] == 1
    assert status['healthy'] is False


def test_action_reap_orphans_terminates_discovered(monkeypatch, tmp_path: Path):
    terminated = []
    monkeypatch.setattr(manager, '_scheduler_pid', lambda _path: None)
    discovered = [[2222, 3333], []]
    monkeypatch.setattr(manager, '_discover_scheduler_pids', lambda **_kwargs: discovered.pop(0))
    monkeypatch.setattr(
        manager,
        '_terminate_pid_list',
        lambda *, root, pids: terminated.extend(list(pids)),  # noqa: ARG005
    )
    code = manager._action_reap_orphans(  # noqa: SLF001
        root=tmp_path,
        lock_path=tmp_path / 'local.lock',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        force=True,
    )
    assert code == 0
    assert terminated == [2222, 3333]


def test_remove_stale_lock_skips_foreign_runtime_scope(tmp_path: Path):
    lock_path = tmp_path / 'local.lock'
    lock_path.write_text(
        json.dumps({'pid': 99999999, 'runtime_scope': 'docker'}, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )
    manager._remove_stale_lock(  # noqa: SLF001
        lock_path,
        runtime_scope='host',
    )
    assert lock_path.exists()


def test_collect_status_marks_scope_mismatch_unhealthy(monkeypatch, tmp_path: Path):
    lock_path = tmp_path / 'local.lock'
    lock_path.write_text(
        json.dumps({'pid': os.getpid(), 'runtime_scope': 'docker'}, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_RUNTIME_SCOPE', 'host')
    monkeypatch.setattr(manager, '_pid_is_alive', lambda _pid: True)
    monkeypatch.setattr(manager, '_discover_scheduler_pids', lambda **_kwargs: [os.getpid()])
    status = manager._collect_status(  # noqa: SLF001
        lock_path=lock_path,
        stop_signal_path=tmp_path / 'stop.signal',
        heartbeat_path=tmp_path / 'heartbeat.json',
        state_path=tmp_path / 'state.json',
        scheduler_module='scripts.maintenance.run_local_scheduler',
        max_heartbeat_age_seconds=300,
    )
    assert status['lock_scope_matches'] is False
    assert status['healthy'] is False
