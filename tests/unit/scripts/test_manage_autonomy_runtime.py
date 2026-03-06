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
        required_services=['runtime', 'gate-ci'],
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
            'all_required_running': True,
            'all_required_healthy': True,
            'service_statuses': {'runtime': {'running': True}},
            'non_running_required_services': [],
            'unhealthy_required_services': [],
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
        required_services=['runtime', 'gate-ci'],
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
        service_names=['runtime', 'gate-ci'],
        build=False,
        timeout_seconds=10,
    )
    assert payload['exit_code'] == 1
    assert payload['issues'] == ['docker_post_up_image_prune_failed']
    assert int(payload['post_up_prune']['returncode']) == 1


def test_dispatch_action_docker_start_does_not_mutate_local_scheduler_state(
    monkeypatch, tmp_path: Path
) -> None:
    local_calls = []

    monkeypatch.setattr(
        module,
        '_dispatch_local',
        lambda **kwargs: local_calls.append(kwargs) or {'exit_code': 0, 'issues': []},
    )
    monkeypatch.setattr(
        module,
        '_dispatch_docker',
        lambda **kwargs: {'exit_code': 0, 'issues': [], 'details': kwargs},  # noqa: ARG005
    )

    args = SimpleNamespace(
        exclusive=True,
        project_name='di-effect-autonomy',
        service_name='runtime',
        docker_timeout_seconds=10,
        build=False,
    )

    payload = module._dispatch_action(  # noqa: SLF001
        root=tmp_path,
        action='start',
        runtime_selected='docker',
        runtime_requested='auto',
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        required_services=['runtime', 'gate-ci'],
        docker_probe={'available': True, 'compose_available': True},
        args=args,
    )
    assert payload['exit_code'] == 0
    assert local_calls == []


def test_resolve_required_services_always_includes_gate_set() -> None:
    services = module._resolve_required_services(  # noqa: SLF001
        primary_service='runtime',
        raw='runtime,custom',
    )
    assert services[0] == 'runtime'
    assert 'custom' in services
    assert 'gate-dev' in services
    assert 'gate-ci' in services
    assert 'gate-docs' in services
    assert 'gate-security' in services


def test_dispatch_docker_doctor_fails_when_required_gate_not_running(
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
            'running': False,
            'healthy': False,
            'all_required_running': False,
            'all_required_healthy': False,
            'service_statuses': {
                'runtime': {'running': True, 'healthy': True},
                'gate-ci': {'running': False, 'healthy': False},
            },
            'non_running_required_services': ['gate-ci'],
            'unhealthy_required_services': ['gate-ci'],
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
        required_services=['runtime', 'gate-ci'],
        project_name='demo',
        service_name='runtime',
        timeout_seconds=5,
        build=False,
        compose_available=False,
        args=args,
        runtime_requested='auto',
    )
    assert payload['exit_code'] == 1
    assert 'docker_required_services_not_running' in payload['issues']


def test_wait_for_runtime_exec_ready_polls_until_running(
    monkeypatch, tmp_path: Path
) -> None:
    statuses = [
        {
            'service_statuses': {'runtime': {'running': False}},
            'running': False,
        },
        {
            'service_statuses': {'runtime': {'running': True}},
            'running': True,
        },
    ]
    monkeypatch.setattr(module, '_collect_docker_status', lambda **kwargs: statuses.pop(0))  # noqa: ARG005
    monkeypatch.setattr(module.time, 'sleep', lambda _seconds: None)
    payload = module._wait_for_runtime_exec_ready(  # noqa: SLF001
        service_name='runtime',
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        timeout_seconds=5,
    )
    assert payload['ready'] is True


def test_wait_for_required_services_ready_polls_until_healthy(
    monkeypatch, tmp_path: Path
) -> None:
    statuses = [
        {
            'all_required_running': True,
            'all_required_healthy': False,
        },
        {
            'all_required_running': True,
            'all_required_healthy': True,
        },
    ]
    monkeypatch.setattr(module, '_collect_docker_status', lambda **kwargs: statuses.pop(0))  # noqa: ARG005
    monkeypatch.setattr(module.time, 'sleep', lambda _seconds: None)
    payload = module._wait_for_required_services_ready(  # noqa: SLF001
        service_name='runtime',
        required_services=['runtime', 'gate-ci'],
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        timeout_seconds=5,
        require_healthy=True,
    )
    assert payload['ready'] is True


def test_dispatch_docker_start_fails_when_required_services_not_ready(
    monkeypatch, tmp_path: Path
) -> None:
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
    monkeypatch.setattr(module, '_docker_up', lambda **kwargs: {'exit_code': 0, 'issues': []})  # noqa: ARG005
    monkeypatch.setattr(
        module,
        '_wait_for_required_services_ready',
        lambda **kwargs: {'ready': False},  # noqa: ARG005
    )
    payload = module._dispatch_docker(  # noqa: SLF001
        root=tmp_path,
        action='start',
        compose_file=compose_file,
        env_file=None,
        required_services=['runtime', 'gate-ci'],
        project_name='demo',
        service_name='runtime',
        timeout_seconds=5,
        build=False,
        compose_available=True,
        args=args,
        runtime_requested='auto',
    )
    assert payload['exit_code'] == 1
    assert payload['issues'] == ['docker_start_required_services_not_ready']


def test_dispatch_docker_recover_fails_when_runtime_exec_not_ready(
    monkeypatch, tmp_path: Path
) -> None:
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
    monkeypatch.setattr(module, '_docker_down', lambda **kwargs: {'exit_code': 0, 'issues': []})  # noqa: ARG005
    monkeypatch.setattr(module, '_docker_up', lambda **kwargs: {'exit_code': 0, 'issues': []})  # noqa: ARG005
    monkeypatch.setattr(
        module,
        '_wait_for_required_services_ready',
        lambda **kwargs: {'ready': True},  # noqa: ARG005
    )
    monkeypatch.setattr(module, '_wait_for_runtime_exec_ready', lambda **kwargs: {'ready': False})  # noqa: ARG005
    payload = module._dispatch_docker(  # noqa: SLF001
        root=tmp_path,
        action='recover',
        compose_file=compose_file,
        env_file=None,
        required_services=['runtime', 'gate-ci'],
        project_name='demo',
        service_name='runtime',
        timeout_seconds=5,
        build=False,
        compose_available=True,
        args=args,
        runtime_requested='auto',
    )
    assert payload['exit_code'] == 1
    assert payload['issues'] == ['docker_recover_runtime_exec_not_ready']
