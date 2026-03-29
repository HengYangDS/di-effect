"""Tests for scripts.maintenance.external_quality_tools."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.maintenance import external_quality_tools as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_docker_ci_toolchain_status_reports_external_quality_tools(tmp_path: Path):
    payload = module._collect_docker_ci_toolchain_status(  # noqa: SLF001
        root=tmp_path,
        runtime_selected='docker',
        docker_status={'running': True, 'service_statuses': {'runtime': {'running': True}}},
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        service_name='runtime',
        timeout_seconds=30,
        compose_base_args=lambda **_kwargs: ['docker', 'compose'],
        safe_run_command=lambda command, **_kwargs: {  # noqa: ARG005
            'returncode': 0,
            'stdout': (
                '{"checked": true, "availability": {"actionlint": true, "hadolint": false, '
                '"shfmt": true, "glab": true}, '
                '"docker_socket_path": "/var/run/docker.sock", '
                '"docker_socket_exists": true, "docker_socket_rw": true, '
                '"gitlab_ci_local_available": true, "act_ready": true, '
                '"gitlab_ready": true, "type_gates_ready": true, '
                '"external_quality_tools": ["actionlint", "hadolint", "shfmt"], '
                '"external_quality_tools_ready": false, "ci_emulation_ready": true}\n'
            ),
            'stderr': '',
        },
        not_checked=lambda **kwargs: {'checked': False, **kwargs},  # noqa: ARG005
        dedupe_order=lambda items: items,
    )

    assert payload['checked'] is True
    assert payload['external_quality_tools'] == ['actionlint', 'hadolint', 'shfmt']
    assert payload['external_quality_tools_ready'] is False
    assert payload['gitlab_ready'] is True
    assert payload['gitlab_validator_available'] is True
    assert payload['gitlab_validator_backends'] == ['glab']
    assert payload['command'][:4] == ['docker', 'compose', 'exec', '-T']


def test_available_gitlab_validators_reports_only_supported_backends(monkeypatch):
    monkeypatch.setattr(
        module,
        'find_executable',
        lambda name: '/usr/bin/{0}'.format(name) if name == 'glab' else None,
    )

    assert module._available_gitlab_validators() == ('glab',)  # noqa: SLF001
