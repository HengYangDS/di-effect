"""Tests for the Docker tox matrix runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.tests.matrix.execution as execution_module
import di_effect_tooling.tests.matrix.tox as module
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_parse_versions_deduplicates_and_preserves_order() -> None:
    values = module.parse_versions('3.12,3.12, 3.13, 3.14')
    assert values == ['3.12', '3.13', '3.14']


def test_version_to_tox_env_maps_supported_minor_versions() -> None:
    assert module.version_to_tox_env('3.12') == 'py312'
    assert module.version_to_tox_env('3.13') == 'py313'
    assert module.version_to_tox_env('3.14') == 'py314'


def test_build_docker_command_without_pull(tmp_path: Path) -> None:
    command = module.build_docker_command(
        root=tmp_path,
        pip_cache_dir=tmp_path / 'var' / 'cache' / 'pip',
        version='3.12',
        tox_env='py312',
        tox_extra_args=['-q'],
    )
    assert command[0] == 'docker'
    assert command[1] == 'run'
    assert 'python:3.12' in command
    assert any(str(token).endswith(':/root/.cache/pip') for token in command)
    assert '--skip-missing-interpreters false' in command[-1]


def test_build_docker_pull_command_uses_plain_argv() -> None:
    command = module.build_docker_pull_command(version='3.12')
    assert command == ['docker', 'pull', 'python:3.12']


def test_resolve_tox_extra_args_adds_default_no_cov_fail() -> None:
    values = module.resolve_tox_extra_args([])
    assert values == ['--', '--no-cov-fail']


def test_resolve_tox_extra_args_appends_default_when_passthrough_missing() -> None:
    values = module.resolve_tox_extra_args(['-q'])
    assert values == ['-q', '--', '--no-cov-fail']


def test_resolve_tox_extra_args_respects_explicit_passthrough() -> None:
    values = module.resolve_tox_extra_args(['--', '--maxfail', '1'])
    assert values == ['--', '--maxfail', '1']


def test_matrix_runs_the_selected_interpreter_through_the_command_plane() -> None:
    args = TestNamespace(
        skip_registry_sync=True,
        allure=False,
        allure_single_file=False,
        no_coverage=True,
        no_cov_fail=True,
        fast=True,
        kernel_convergence_close_first=False,
        report_dir=None,
        report_name=None,
        env_file=None,
        no_env_file=True,
        cov_fail_under=None,
        cov_epsilon=None,
        workers=None,
        maxfail=None,
        durations=None,
        pytest_args=None,
    )
    context = execution_module._RunContext(  # noqa: SLF001
        python_exe='/tmp/py313/bin/python',
        report_dir=Path('/tmp/reports/py313'),
        reports_root=Path('/tmp/reports'),
        pytest_args=[],
        first=True,
        evidence_dir=None,
        env_name='py313',
    )

    command = execution_module._build_run_args(context, args)  # noqa: SLF001

    assert command[:3] == ['di-effect', 'test', 'run']


def test_matrix_binds_the_selected_interpreter_to_the_command_plane_env(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        execution_module.discovery_helpers,
        '_build_env_for_python',
        lambda _python_exe, base_env: dict(base_env),
    )
    monkeypatch.setattr(
        execution_module,
        'apply_pythonpath',
        lambda env, _root: env,
    )

    env = execution_module._apply_env_defaults(  # noqa: SLF001
        '/tmp/py313/bin/python',
        {'PATH': '/usr/bin'},
        Path('/tmp/repo'),
    )

    assert env['DI_EFFECT_PYTHON'] == '/tmp/py313/bin/python'
    assert env['DI_EFFECT_ALLOW_EXTERNAL_PYTHON'] == '1'


def test_run_fails_when_supported_version_set_is_partial(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    args = TestNamespace(
        versions='3.12',
        report_path='var/reports/tests/tox_docker_matrix_report.json',
        pip_cache_dir='var/cache/pip/tox-docker-matrix',
        stop_on_failure=False,
        pull=False,
        timeout_seconds=120,
        tox_extra_args=[],
        require_full_supported_set=True,
    )
    code = module.run(args)
    assert code == 1
    report_path = tmp_path / 'var' / 'reports' / 'tests' / 'tox_docker_matrix_report.json'
    payload = load_json_mapping_file(report_path)
    assert isinstance(payload['generated_at'], str)
    assert payload['ok'] is False
    assert payload['reason'] == 'supported_version_set_mismatch'


def test_run_executes_pull_and_run_without_host_bash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commands = []

    def _fake_run_command(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        commands.append(list(command))
        return command_result()

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'run_command', _fake_run_command)
    args = TestNamespace(
        versions='3.12',
        report_path='var/reports/tests/tox_docker_matrix_report.json',
        pip_cache_dir='var/cache/pip/tox-docker-matrix',
        stop_on_failure=False,
        pull=True,
        timeout_seconds=120,
        tox_extra_args=[],
        require_full_supported_set=False,
    )

    code = module.run(args)

    assert code == 0
    assert commands[0] == ['docker', 'pull', 'python:3.12']
    assert commands[1][0:2] == ['docker', 'run']
    assert commands[1][0] != 'bash'
    image_index = commands[1].index('python:3.12')
    assert commands[1][image_index + 1 : image_index + 3] == ['bash', '-lc']


def test_run_writes_shared_command_payload_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    results = [
        command_result(stdout='pull-ok'),
        command_result(stdout='run-ok'),
    ]

    def _fake_run_command(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        _ = command
        return results.pop(0)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'run_command', _fake_run_command)
    args = TestNamespace(
        versions='3.12',
        report_path='var/reports/tests/tox_docker_matrix_report.json',
        pip_cache_dir='var/cache/pip/tox-docker-matrix',
        stop_on_failure=False,
        pull=True,
        timeout_seconds=120,
        tox_extra_args=[],
        require_full_supported_set=False,
    )

    code = module.run(args)
    payload = load_json_mapping_file(
        tmp_path / 'var' / 'reports' / 'tests' / 'tox_docker_matrix_report.json'
    )
    record = payload['records'][0]

    assert code == 0
    assert isinstance(payload['generated_at'], str)
    assert payload['ok'] is True
    assert record['python_version'] == '3.12'
    assert record['tox_env'] == 'py312'
    assert record['ok'] is True
    assert record['pull_command'] == ['docker', 'pull', 'python:3.12']
    assert record['pull_stdout'] == 'pull-ok'
    assert record['stdout'] == 'run-ok'
