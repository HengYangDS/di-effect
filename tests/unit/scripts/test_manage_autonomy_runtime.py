"""Tests for scripts.maintenance.manage_autonomy_runtime."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

from scripts.maintenance import manage_autonomy_runtime as runtime

# ============================================================================
# Tests
# ============================================================================


def test_resolve_runtime_auto_requires_docker_when_unavailable():
    selected, reason = runtime._resolve_runtime(  # noqa: SLF001
        action='status',
        docker_probe={'available': False, 'reason': 'docker_not_found'},
    )
    assert selected == 'docker'
    assert reason == 'docker_not_found'


def test_resolve_runtime_startup_action_forces_local():
    selected, reason = runtime._resolve_runtime(  # noqa: SLF001
        action='enable-startup',
        docker_probe={'available': True, 'reason': ''},
    )
    assert selected == 'local'
    assert reason == 'startup_actions_are_host_local_only'


def test_probe_docker_reports_not_found(monkeypatch):
    monkeypatch.setattr(runtime, 'find_executable', lambda _name: None)
    probe = runtime._probe_docker(timeout_seconds=5)  # noqa: SLF001
    assert probe['available'] is False
    assert probe['reason'] == 'docker_not_found'


def test_dispatch_local_forwards_flags(monkeypatch):
    captured = {}

    def _fake_run(args):  # noqa: ANN001
        captured['action'] = args.action
        captured['require_orphan_free'] = args.require_orphan_free
        captured['strict_audit'] = args.strict_audit
        return 0

    monkeypatch.setattr(runtime.manage_autonomy_service, '_run', _fake_run)  # noqa: SLF001
    result = runtime._dispatch_local(  # noqa: SLF001
        action='doctor',
        args=SimpleNamespace(
            scheduler_args='--profile daily',
            python_executable='',
            platform='auto',
            max_heartbeat_age_seconds=300,
            require_running=True,
            require_healthy=True,
            require_orphan_free=True,
            require_startup=False,
            strict_audit=True,
            cleanup_mcp=False,
            force=True,
        ),
    )
    assert result['exit_code'] == 0
    assert captured['action'] == 'doctor'
    assert captured['require_orphan_free'] is True
    assert captured['strict_audit'] is True


def test_dispatch_action_docker_start_reconciles_local(monkeypatch, tmp_path):
    local_actions = []

    def _fake_local(*, action: str, args):  # noqa: ANN001
        _ = args
        local_actions.append(action)
        return {'exit_code': 0, 'issues': []}

    monkeypatch.setattr(runtime, '_dispatch_local', _fake_local)
    monkeypatch.setattr(
        runtime,
        '_dispatch_docker',
        lambda **_kwargs: {'exit_code': 0, 'issues': []},
    )
    result = runtime._dispatch_action(  # noqa: SLF001
        root=tmp_path,
        action='start',
        runtime_selected='docker',
        runtime_requested='auto',
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        docker_probe={'available': True, 'reason': ''},
        args=SimpleNamespace(
            exclusive=True,
            project_name='di-effect-autonomy',
            service_name='autonomy-runtime',
            container_name='di-effect-autonomy-runtime',
            docker_timeout_seconds=20,
            build=False,
            scheduler_args='--profile daily',
            python_executable='',
            platform='auto',
            max_heartbeat_age_seconds=300,
            require_running=False,
            require_healthy=False,
            require_orphan_free=True,
            require_startup=False,
            strict_audit=False,
            cleanup_mcp=False,
            force=True,
        ),
    )
    assert result['exit_code'] == 0
    assert local_actions == ['stop', 'reap-orphans']


def test_dispatch_action_rejects_local_runtime_for_core_actions(tmp_path):
    result = runtime._dispatch_action(  # noqa: SLF001
        root=tmp_path,
        action='status',
        runtime_selected='local',
        runtime_requested='auto',
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        docker_probe={'available': False, 'reason': 'docker_not_found'},
        args=SimpleNamespace(
            exclusive=True,
            project_name='di-effect-autonomy',
            service_name='autonomy-runtime',
            container_name='di-effect-autonomy-runtime',
            docker_timeout_seconds=20,
            build=False,
            scheduler_args='--profile daily',
            python_executable='',
            platform='auto',
            max_heartbeat_age_seconds=300,
            require_running=False,
            require_healthy=False,
            require_orphan_free=True,
            require_startup=False,
            strict_audit=False,
            cleanup_mcp=False,
            force=True,
        ),
    )
    assert result['exit_code'] == 1
    assert 'local_runtime_forbidden_docker_only_policy' in result['issues']


def test_run_writes_report_with_auto_docker_requirement(monkeypatch, tmp_path):
    monkeypatch.setattr(runtime, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        runtime,
        '_probe_docker',
        lambda timeout_seconds: {'available': False, 'reason': 'docker_not_found'},  # noqa: ARG005
    )
    monkeypatch.setattr(
        runtime,
        '_dispatch_action',
        lambda **_kwargs: {'exit_code': 0, 'issues': []},
    )
    monkeypatch.setattr(
        runtime, '_collect_local_status', lambda **_kwargs: {'running': True, 'healthy': True}
    )
    monkeypatch.setattr(
        runtime, '_collect_docker_status', lambda **_kwargs: {'running': False, 'healthy': False}
    )
    monkeypatch.setattr(
        runtime.manage_autonomy_service,  # noqa: SLF001
        '_inspect_legacy_windows_scheduler_tasks',
        lambda: {
            'supported': True,
            'prefix': 'di-effect-autonomous-',
            'query_exit_code': 0,
            'query_error': '',
            'detected': [],
        },
    )

    args = SimpleNamespace(
        action='status',
        runtime='auto',
        compose_file='tools/autonomy/docker-compose.autonomy-dev.yml',
        env_file='.config/env/tools/.env.tools.local',
        project_name='di-effect-autonomy',
        service_name='autonomy-runtime',
        container_name='di-effect-autonomy-runtime',
        report_path='var/artifacts/autonomy/autonomy_runtime_report.json',
        state_path='var/tools/autonomy/runtime/runtime_state.json',
        max_heartbeat_age_seconds=300,
        require_running=False,
        require_healthy=False,
        require_orphan_free=True,
        require_ci_emulation=True,
        require_startup=False,
        strict_audit=False,
        cleanup_mcp=False,
        force=True,
        exclusive=True,
        build=False,
        docker_timeout_seconds=20,
        scheduler_args='--profile daily --cycle-phase full --verify-mode fast',
        python_executable='',
        platform='auto',
    )
    code = runtime._run(args)  # noqa: SLF001
    assert code == 0

    report = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'autonomy_runtime_report.json'
    payload = json.loads(report.read_text(encoding='utf-8'))
    assert payload['selected_runtime'] == 'docker'
    assert payload['fallback_reason'] == 'docker_not_found'
    assert payload['exit_code'] == 0


def test_run_doctor_flags_host_legacy_windows_scheduler_tasks(monkeypatch, tmp_path):
    monkeypatch.setattr(runtime, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        runtime,
        '_probe_docker',
        lambda timeout_seconds: {'available': False, 'reason': 'docker_not_found'},  # noqa: ARG005
    )
    monkeypatch.setattr(
        runtime,
        '_dispatch_action',
        lambda **_kwargs: {'exit_code': 0, 'issues': []},
    )
    monkeypatch.setattr(
        runtime, '_collect_local_status', lambda **_kwargs: {'running': True, 'healthy': True}
    )
    monkeypatch.setattr(
        runtime, '_collect_docker_status', lambda **_kwargs: {'running': False, 'healthy': False}
    )
    monkeypatch.setattr(
        runtime.manage_autonomy_service,  # noqa: SLF001
        '_inspect_legacy_windows_scheduler_tasks',
        lambda: {
            'supported': True,
            'prefix': 'di-effect-autonomous-',
            'query_exit_code': 0,
            'query_error': '',
            'detected': ['di-effect-autonomous-poll'],
        },
    )
    args = SimpleNamespace(
        action='doctor',
        runtime='auto',
        compose_file='tools/autonomy/docker-compose.autonomy-dev.yml',
        env_file='.config/env/tools/.env.tools.local',
        project_name='di-effect-autonomy',
        service_name='autonomy-runtime',
        container_name='di-effect-autonomy-runtime',
        report_path='var/artifacts/autonomy/autonomy_runtime_report.json',
        state_path='var/tools/autonomy/runtime/runtime_state.json',
        max_heartbeat_age_seconds=300,
        require_running=False,
        require_healthy=False,
        require_orphan_free=True,
        require_ci_emulation=True,
        require_startup=False,
        strict_audit=False,
        cleanup_mcp=False,
        force=True,
        exclusive=True,
        build=False,
        docker_timeout_seconds=20,
        scheduler_args='--profile daily --cycle-phase full --verify-mode fast',
        python_executable='',
        platform='auto',
    )
    code = runtime._run(args)  # noqa: SLF001
    assert code == 1
    report = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'autonomy_runtime_report.json'
    payload = json.loads(report.read_text(encoding='utf-8'))
    assert 'host_legacy_windows_scheduler_tasks_detected' in payload['issues']


def test_collect_docker_ci_toolchain_status_parses_payload(monkeypatch, tmp_path):
    monkeypatch.setattr(
        runtime,
        '_safe_run_command',
        lambda command, **_kwargs: {  # noqa: ARG005
            'returncode': 0,
            'stdout': json.dumps(
                {
                    'checked': True,
                    'ci_emulation_ready': True,
                    'availability': {'act': True, 'docker': True},
                    'gitlab_ci_local_available': True,
                    'docker_socket_exists': True,
                    'docker_socket_rw': True,
                },
                ensure_ascii=True,
            ),
            'stderr': '',
        },
    )
    payload = runtime._collect_docker_ci_toolchain_status(  # noqa: SLF001
        root=tmp_path,
        runtime_selected='docker',
        docker_status={'running': True},
        container_name='di-effect-autonomy-runtime',
        timeout_seconds=10,
    )
    assert payload['checked'] is True
    assert payload['ci_emulation_ready'] is True


def test_run_doctor_flags_ci_emulation_not_ready(monkeypatch, tmp_path):
    monkeypatch.setattr(runtime, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        runtime,
        '_probe_docker',
        lambda timeout_seconds: {'available': True, 'reason': ''},  # noqa: ARG005
    )
    monkeypatch.setattr(
        runtime,
        '_dispatch_action',
        lambda **_kwargs: {'exit_code': 0, 'issues': []},
    )
    monkeypatch.setattr(
        runtime, '_collect_local_status', lambda **_kwargs: {'running': False, 'healthy': False}
    )
    monkeypatch.setattr(
        runtime, '_collect_docker_status', lambda **_kwargs: {'running': True, 'healthy': True}
    )
    monkeypatch.setattr(
        runtime.manage_autonomy_service,  # noqa: SLF001
        '_inspect_legacy_windows_scheduler_tasks',
        lambda: {
            'supported': True,
            'prefix': 'di-effect-autonomous-',
            'query_exit_code': 0,
            'query_error': '',
            'detected': [],
        },
    )
    monkeypatch.setattr(
        runtime,
        '_collect_docker_ci_toolchain_status',
        lambda **_kwargs: {
            'checked': True,
            'ci_emulation_ready': False,
            'availability': {'act': False, 'docker': True},
        },
    )
    args = SimpleNamespace(
        action='doctor',
        runtime='auto',
        compose_file='tools/autonomy/docker-compose.autonomy-dev.yml',
        env_file='.config/env/tools/.env.tools.local',
        project_name='di-effect-autonomy',
        service_name='autonomy-runtime',
        container_name='di-effect-autonomy-runtime',
        report_path='var/artifacts/autonomy/autonomy_runtime_report.json',
        state_path='var/tools/autonomy/runtime/runtime_state.json',
        max_heartbeat_age_seconds=300,
        require_running=False,
        require_healthy=False,
        require_orphan_free=True,
        require_ci_emulation=True,
        require_startup=False,
        strict_audit=False,
        cleanup_mcp=False,
        force=True,
        exclusive=True,
        build=False,
        docker_timeout_seconds=20,
        scheduler_args='--profile daily --cycle-phase full --verify-mode fast',
        python_executable='',
        platform='auto',
    )
    code = runtime._run(args)  # noqa: SLF001
    assert code == 1
    report = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'autonomy_runtime_report.json'
    payload = json.loads(report.read_text(encoding='utf-8'))
    assert 'docker_ci_emulation_not_ready' in payload['issues']
