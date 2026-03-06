"""Tests for scripts.maintenance.manage_autonomy_runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import manage_autonomy_runtime as module

# ============================================================================
# Tests
# ============================================================================


def test_probe_docker_keeps_doctor_compatible_when_compose_missing(
    monkeypatch,
) -> None:
    def fake_safe_run(command, *, timeout_seconds, cwd=None):  # noqa: ARG001
        if command[:3] == ['docker', 'compose', 'version']:
            return {'returncode': 1, 'stdout': '', 'stderr': 'compose missing'}
        if command[:2] == ['docker', 'info']:
            return {'returncode': 0, 'stdout': 'ok', 'stderr': ''}
        raise AssertionError(command)

    monkeypatch.setattr(module, 'find_executable', lambda name: '/usr/bin/docker')
    monkeypatch.setattr(module, '_safe_run_command', fake_safe_run)

    payload = module._probe_docker(timeout_seconds=5)  # noqa: SLF001
    assert payload['available'] is True
    assert payload['compose_available'] is False
    assert payload['reason'] == 'docker_compose_unavailable'


def test_dispatch_docker_start_requires_compose_plugin(tmp_path: Path) -> None:
    compose_file = tmp_path / 'docker-compose.yml'
    compose_file.write_text('services: {}\n', encoding='utf-8')
    args = SimpleNamespace(
        require_running=False,
        require_healthy=False,
        require_orphan_free=True,
        require_startup=False,
        strict_audit=False,
        cleanup_mcp=False,
        force=True,
    )

    payload = module._dispatch_docker(  # noqa: SLF001
        root=tmp_path,
        action='start',
        compose_file=compose_file,
        env_file=None,
        project_name='demo',
        service_name='runtime',
        timeout_seconds=5,
        build=False,
        compose_available=False,
        args=args,
        runtime_requested='auto',
    )
    assert payload['exit_code'] == 1
    assert payload['issues'] == ['docker_compose_unavailable_for_lifecycle_action']


def test_dispatch_docker_doctor_does_not_require_compose_plugin(
    monkeypatch, tmp_path: Path
) -> None:
    compose_file = tmp_path / 'docker-compose.yml'
    compose_file.write_text('services: {}\n', encoding='utf-8')
    args = SimpleNamespace(
        require_running=True,
        require_healthy=True,
        require_orphan_free=True,
        require_startup=False,
        strict_audit=False,
        cleanup_mcp=False,
        force=True,
    )
    monkeypatch.setattr(
        module,
        '_collect_docker_status',
        lambda **kwargs: {  # noqa: ARG005
            'running': True,
            'healthy': True,
            'orphan_containers': [],
        },
    )
    monkeypatch.setattr(
        module,
        '_docker_exec_autonomy_service',
        lambda **kwargs: {'exit_code': 0, 'stdout': '', 'stderr': ''},  # noqa: ARG005
    )

    payload = module._dispatch_docker(  # noqa: SLF001
        root=tmp_path,
        action='doctor',
        compose_file=compose_file,
        env_file=None,
        project_name='demo',
        service_name='runtime',
        timeout_seconds=5,
        build=False,
        compose_available=False,
        args=args,
        runtime_requested='auto',
    )
    assert payload['exit_code'] == 0
    assert payload['issues'] == []


def test_docker_up_marks_failure_when_post_up_prune_fails(
    monkeypatch, tmp_path: Path
) -> None:
    responses = [
        {'returncode': 0, 'stdout': 'up-ok', 'stderr': ''},
        {'returncode': 1, 'stdout': '', 'stderr': 'prune-failed'},
    ]

    def fake_safe_run(command, *, cwd=None, timeout_seconds=0):  # noqa: ARG001
        _ = command
        return responses.pop(0)

    monkeypatch.setattr(module, '_safe_run_command', fake_safe_run)

    payload = module._docker_up(  # noqa: SLF001
        root=tmp_path,
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='di-effect-autonomy',
        service_name='runtime',
        build=False,
        timeout_seconds=10,
    )
    assert payload['exit_code'] == 1
    assert payload['issues'] == ['docker_post_up_image_prune_failed']
    assert int(payload['post_up_prune']['returncode']) == 1
