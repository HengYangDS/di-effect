"""Tests for scripts.run.run_tox_docker_matrix."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_tox_docker_matrix

# ============================================================================
# Tests
# ============================================================================


def test_parse_versions_deduplicates_and_preserves_order():
    values = run_tox_docker_matrix._parse_versions('3.8,3.8, 3.9')  # noqa: SLF001
    assert values == ['3.8', '3.9']


def test_version_to_tox_env_maps_supported_minor_versions():
    assert run_tox_docker_matrix._version_to_tox_env('3.6') == 'py36'  # noqa: SLF001
    assert run_tox_docker_matrix._version_to_tox_env('3.13') == 'py313'  # noqa: SLF001


def test_build_docker_command_without_pull(tmp_path: Path):
    command = run_tox_docker_matrix._build_docker_command(  # noqa: SLF001
        root=tmp_path,
        pip_cache_dir=tmp_path / 'var' / 'cache' / 'pip',
        version='3.10',
        tox_env='py310',
        tox_extra_args=['-q'],
    )
    assert command[0] == 'docker'
    assert command[1] == 'run'
    assert 'python:3.10' in command
    assert any(str(token).endswith(':/root/.cache/pip') for token in command)
    assert '--skip-missing-interpreters false' in command[-1]
    assert 'scripts.env.install_requirements --group dev --require-lock' in command[-1]


def test_build_docker_pull_command_uses_plain_argv():
    command = run_tox_docker_matrix._build_docker_pull_command(version='3.10')  # noqa: SLF001
    assert command == ['docker', 'pull', 'python:3.10']


def test_resolve_tox_extra_args_adds_default_no_cov_fail():
    values = run_tox_docker_matrix._resolve_tox_extra_args([])  # noqa: SLF001
    assert values == ['--', '--no-cov-fail']


def test_resolve_tox_extra_args_appends_default_when_passthrough_missing():
    values = run_tox_docker_matrix._resolve_tox_extra_args(['-q'])  # noqa: SLF001
    assert values == ['-q', '--', '--no-cov-fail']


def test_resolve_tox_extra_args_respects_explicit_passthrough():
    values = run_tox_docker_matrix._resolve_tox_extra_args(['--', '--maxfail', '1'])  # noqa: SLF001
    assert values == ['--', '--maxfail', '1']


def test_run_fails_when_supported_version_set_is_partial(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(run_tox_docker_matrix, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        versions='3.10,3.11',
        report_path='var/reports/tests/tox_docker_matrix_report.json',
        pip_cache_dir='var/cache/pip/tox-docker-matrix',
        stop_on_failure=False,
        pull=False,
        timeout_seconds=120,
        tox_extra_args=[],
        require_full_supported_set=True,
    )
    code = run_tox_docker_matrix._run(args)  # noqa: SLF001
    assert code == 1
    report_path = tmp_path / 'var' / 'reports' / 'tests' / 'tox_docker_matrix_report.json'
    payload = json.loads(report_path.read_text(encoding='utf-8'))
    assert payload['ok'] is False
    assert payload['reason'] == 'supported_version_set_mismatch'


def test_run_executes_pull_and_run_without_host_bash(tmp_path: Path, monkeypatch):
    commands = []

    def _fake_run_command(command, **_kwargs):  # noqa: ANN001
        commands.append(list(command))
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(run_tox_docker_matrix, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_tox_docker_matrix, 'run_command', _fake_run_command)
    args = SimpleNamespace(
        versions='3.10',
        report_path='var/reports/tests/tox_docker_matrix_report.json',
        pip_cache_dir='var/cache/pip/tox-docker-matrix',
        stop_on_failure=False,
        pull=True,
        timeout_seconds=120,
        tox_extra_args=[],
        require_full_supported_set=False,
    )

    code = run_tox_docker_matrix._run(args)  # noqa: SLF001

    assert code == 0
    assert commands[0] == ['docker', 'pull', 'python:3.10']
    assert commands[1][0:2] == ['docker', 'run']
    assert commands[1][0] != 'bash'
    image_index = commands[1].index('python:3.10')
    assert commands[1][image_index + 1 : image_index + 3] == ['bash', '-lc']
