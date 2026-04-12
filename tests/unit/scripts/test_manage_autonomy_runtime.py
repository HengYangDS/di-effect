"""Tests for scripts.maintenance.manage_autonomy_runtime."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import manage_autonomy_runtime as module
from tests._toml import write_toml_mapping_text_file

docker_module = module.docker_runtime
docker_services_module = module.docker_runtime_services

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

    monkeypatch.setattr(docker_module, 'find_executable', lambda name: '/usr/bin/docker')
    monkeypatch.setattr(docker_module, '_safe_run_command', fake_safe_run)

    payload = docker_module.probe_docker_runtime(timeout_seconds=5)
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

    payload = docker_module.dispatch_docker_runtime_action(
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
        docker_services_module,
        'collect_docker_runtime_status',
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
        docker_module,
        '_docker_exec_autonomy_service',
        lambda **kwargs: {'exit_code': 0, 'stdout': '', 'stderr': ''},  # noqa: ARG005
    )

    payload = docker_module.dispatch_docker_runtime_action(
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


def test_docker_up_marks_failure_when_post_up_prune_fails(monkeypatch, tmp_path: Path) -> None:
    responses = [
        {'returncode': 0, 'stdout': 'up-ok', 'stderr': ''},
        {'returncode': 1, 'stdout': '', 'stderr': 'prune-failed'},
    ]

    def fake_safe_run(command, *, cwd=None, timeout_seconds=0):  # noqa: ARG001
        _ = command
        return responses.pop(0)

    monkeypatch.setattr(docker_services_module, '_safe_run_command', fake_safe_run)

    payload = docker_services_module.docker_up_runtime(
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
    docker_calls = []
    monkeypatch.setattr(
        docker_module,
        'dispatch_docker_runtime_action',
        lambda **kwargs: (
            docker_calls.append(kwargs) or {'exit_code': 0, 'issues': [], 'details': kwargs}
        ),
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
    assert len(docker_calls) == 1


def test_resolve_required_services_always_includes_gate_set() -> None:
    services = docker_services_module.resolve_required_services(
        primary_service='runtime',
        raw='runtime,custom',
    )
    assert services[0] == 'runtime'
    assert 'custom' in services
    assert 'gate-dev' in services
    assert 'gate-ci' in services
    assert 'gate-docs' in services
    assert 'gate-security' in services


def test_resolve_required_services_uses_primary_service_ssot_when_raw_missing() -> None:
    services = docker_services_module.resolve_required_services(
        primary_service='custom-runtime',
        raw='',
    )
    assert services[0] == 'custom-runtime'
    assert 'runtime' not in services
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
        docker_services_module,
        'collect_docker_runtime_status',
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
        docker_module,
        '_docker_exec_autonomy_service',
        lambda **kwargs: {'exit_code': 0, 'stdout': '', 'stderr': ''},  # noqa: ARG005
    )
    payload = docker_module.dispatch_docker_runtime_action(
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


def test_wait_for_runtime_exec_ready_polls_until_running(monkeypatch, tmp_path: Path) -> None:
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
    monkeypatch.setattr(
        docker_services_module, 'collect_docker_runtime_status', lambda **kwargs: statuses.pop(0)
    )  # noqa: ARG005
    monkeypatch.setattr(docker_services_module.time, 'sleep', lambda _seconds: None)
    payload = docker_services_module.wait_for_runtime_exec_ready(
        service_name='runtime',
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        timeout_seconds=5,
    )
    assert payload['ready'] is True


def test_wait_for_required_services_ready_polls_until_healthy(monkeypatch, tmp_path: Path) -> None:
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
    monkeypatch.setattr(
        docker_services_module, 'collect_docker_runtime_status', lambda **kwargs: statuses.pop(0)
    )  # noqa: ARG005
    monkeypatch.setattr(docker_services_module.time, 'sleep', lambda _seconds: None)
    payload = docker_services_module.wait_for_required_services_ready(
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
    monkeypatch.setattr(
        docker_services_module, 'docker_up_runtime', lambda **kwargs: {'exit_code': 0, 'issues': []}
    )  # noqa: ARG005
    monkeypatch.setattr(
        docker_services_module,
        'wait_for_required_services_ready',
        lambda **kwargs: {'ready': False},  # noqa: ARG005
    )
    payload = docker_module.dispatch_docker_runtime_action(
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
    monkeypatch.setattr(
        docker_module, '_docker_down', lambda **kwargs: {'exit_code': 0, 'issues': []}
    )  # noqa: ARG005
    monkeypatch.setattr(
        docker_services_module, 'docker_up_runtime', lambda **kwargs: {'exit_code': 0, 'issues': []}
    )  # noqa: ARG005
    monkeypatch.setattr(
        docker_services_module,
        'wait_for_required_services_ready',
        lambda **kwargs: {'ready': True},  # noqa: ARG005
    )
    monkeypatch.setattr(
        docker_services_module, 'wait_for_runtime_exec_ready', lambda **kwargs: {'ready': False}
    )  # noqa: ARG005
    payload = docker_module.dispatch_docker_runtime_action(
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


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'manage_autonomy_runtime.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'action = "doctor"',
                'runtime = "docker"',
                'compose_file = "tools/autonomy/docker-compose.custom.yml"',
                'env_file = ".config/env/tools/.env.custom.local"',
                'project_name = "di-effect-autonomy-custom"',
                'service_name = "runtime-custom"',
                'required_services = "runtime-custom,gate-ci"',
                'report_path = "var/artifacts/autonomy/custom/runtime_report.json"',
                'state_path = "var/tools/autonomy/custom/runtime_state.json"',
                'max_heartbeat_age_seconds = 120',
                'require_running = true',
                'require_healthy = true',
                'require_orphan_free = false',
                'require_ci_emulation = false',
                'require_startup = false',
                'strict_audit = true',
                'cleanup_mcp = true',
                'force = false',
                'exclusive = false',
                'build = true',
                'docker_timeout_seconds = 90',
                'scheduler_args = "--profile weekly"',
                'python_executable = "python-custom"',
                'platform = "docker"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_MANAGE_AUTONOMY_RUNTIME_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded._DEFAULTS.action == 'doctor'  # noqa: SLF001
        assert reloaded._DEFAULTS.runtime == 'docker'  # noqa: SLF001
        assert reloaded._DEFAULTS.compose_file == 'tools/autonomy/docker-compose.custom.yml'  # noqa: SLF001
        assert reloaded._DEFAULTS.env_file == '.config/env/tools/.env.custom.local'  # noqa: SLF001
        assert reloaded._DEFAULTS.project_name == 'di-effect-autonomy-custom'  # noqa: SLF001
        assert reloaded._DEFAULTS.service_name == 'runtime-custom'  # noqa: SLF001
        assert reloaded._DEFAULTS.required_services == 'runtime-custom,gate-ci'  # noqa: SLF001
        assert reloaded._DEFAULTS.max_heartbeat_age_seconds == 120  # noqa: SLF001
        assert reloaded._DEFAULTS.require_running is True  # noqa: SLF001
        assert reloaded._DEFAULTS.require_orphan_free is False  # noqa: SLF001
        assert reloaded._DEFAULTS.cleanup_mcp is True  # noqa: SLF001
        assert reloaded._DEFAULTS.force is False  # noqa: SLF001
        assert reloaded._DEFAULTS.exclusive is False  # noqa: SLF001
        assert reloaded._DEFAULTS.build is True  # noqa: SLF001
        assert reloaded._DEFAULTS.docker_timeout_seconds == 90  # noqa: SLF001
        assert reloaded._DEFAULTS.scheduler_args == '--profile weekly'  # noqa: SLF001
        assert reloaded._DEFAULTS.python_executable == 'python-custom'  # noqa: SLF001
        assert reloaded._DEFAULTS.platform == 'docker'  # noqa: SLF001
    finally:
        monkeypatch.delenv('DI_EFFECT_MANAGE_AUTONOMY_RUNTIME_PROFILE_PATH', raising=False)
        importlib.reload(reloaded)
