"""Tests for di_effect_tooling.repo.docker_exec helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.docker_exec import build_docker_exec_command
from di_effect_tooling.repo.docker_exec import build_host_exec_command
from di_effect_tooling.repo.docker_exec import normalize_command_output
from di_effect_tooling.repo.docker_exec import resolve_compose_service_container_id

# ============================================================================
# Tests
# ============================================================================


def test_normalize_command_output_handles_none_and_bytes():
    assert normalize_command_output(None) == ''
    assert normalize_command_output(b'gate-ready') == 'gate-ready'


def test_build_docker_exec_command_sorts_env_and_opens_stdin():
    command = build_docker_exec_command(
        container_id='container-123',
        command=['python', '-c', 'pass'],
        env={'B': '2', 'A': '1'},
        stdin_open=True,
        workdir='/workspace/shadow',
    )

    assert command == [
        'docker',
        'exec',
        '-i',
        '-w',
        '/workspace/shadow',
        '-e',
        'A=1',
        '-e',
        'B=2',
        'container-123',
        'python',
        '-c',
        'pass',
    ]


def test_build_host_exec_command_supports_workdir_without_container_id():
    command = build_host_exec_command(
        compose_base_command=['docker', 'compose', '-f', 'compose.yml'],
        service_name='gate-dev',
        command=['git', 'status', '--short'],
        env={'B': '2', 'A': '1'},
        workdir='/workspace/shadow',
    )

    assert command == [
        'docker',
        'compose',
        '-f',
        'compose.yml',
        'exec',
        '-T',
        '-w',
        '/workspace/shadow',
        '-e',
        'A=1',
        '-e',
        'B=2',
        'gate-dev',
        'git',
        'status',
        '--short',
    ]


def test_resolve_compose_service_container_id_returns_first_running_container():
    captured = {}

    def _fake_run_capture(command, *, cwd):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        return 0, 'abc123\ndef456\n', ''

    container_id = resolve_compose_service_container_id(
        root=Path('/repo'),
        compose_base_command=['docker', 'compose', '-f', 'compose.yml'],
        service_name='gate-dev',
        run_capture=_fake_run_capture,
    )

    assert container_id == 'abc123'
    assert captured['command'] == ['docker', 'compose', '-f', 'compose.yml', 'ps', '-q', 'gate-dev']
    assert captured['cwd'] == Path('/repo')


def test_resolve_compose_service_container_id_prefers_direct_docker_ps_query():
    calls = []

    def _fake_run_capture(command, *, cwd):  # noqa: ANN001
        calls.append((list(command), cwd))
        return 0, 'gate-container\n', ''

    container_id = resolve_compose_service_container_id(
        root=Path('/repo'),
        compose_base_command=['docker', 'compose', '-f', 'compose.yml'],
        service_name='gate-dev',
        project_name='di-effect',
        run_capture=_fake_run_capture,
    )

    assert container_id == 'gate-container'
    assert calls == [
        (
            [
                'docker',
                'ps',
                '-q',
                '--filter',
                'label=com.docker.compose.project=di-effect',
                '--filter',
                'label=com.docker.compose.service=gate-dev',
            ],
            Path('/repo'),
        )
    ]
