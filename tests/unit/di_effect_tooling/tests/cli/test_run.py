"""Tests for the default test-suite runner runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.tests.cli.run as module
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _evidence(tmp_path: Path) -> TestNamespace:
    return TestNamespace(
        evidence_dir=tmp_path,
        emit=lambda *_args, **_kwargs: None,
    )


def _runner_args() -> TestNamespace:
    return TestNamespace(
        verbose_output=False,
        skip_registry_sync=False,
    )


def _write_empty_file(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('', encoding='utf-8')
    return path


def _patch_run_test_suite_common(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    *,
    pytest_exit_code: int,
    coverage_exit_code: int,
    allure_exit_code: int,
) -> dict:
    calls = {'allure': 0, 'coverage': 0, 'finalize': []}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module.EvidenceSession, 'from_args', lambda **_kwargs: _evidence(tmp_path))
    monkeypatch.setattr(module, 'apply_selection_presets', lambda *_args: None)
    monkeypatch.setattr(module, 'apply_fast_mode', lambda *_args: None)
    monkeypatch.setattr(module, 'apply_env_workers', lambda *_args: None)
    monkeypatch.setattr(module, 'apply_env_durations', lambda *_args: None)
    monkeypatch.setattr(module, 'apply_env_cov_epsilon', lambda *_args: None)
    monkeypatch.setattr(module, 'normalize_paths', lambda *_args: None)
    monkeypatch.setattr(module, 'apply_pythonpath', lambda: {'PYTHONPATH': 'packages'})
    monkeypatch.setattr(module, '_load_suite_runtime_env', lambda *_args: None)
    monkeypatch.setattr(module, '_prepare_report_env', lambda *_args: tmp_path / 'reports')
    monkeypatch.setattr(module, 'run_registry_sync', lambda *_args: 0)
    monkeypatch.setattr(module, '_run_pytest_suite', lambda *_args: pytest_exit_code)

    def _coverage(*_args: object) -> int:
        calls['coverage'] = int(calls['coverage']) + 1
        return coverage_exit_code

    def _allure(*_args: object) -> int:
        calls['allure'] = int(calls['allure']) + 1
        return allure_exit_code

    def _finalize(*_args: object, **kwargs: object) -> None:
        calls['finalize'].append(dict(kwargs))  # type: ignore[union-attr]

    monkeypatch.setattr(module, '_enforce_coverage_threshold', _coverage)
    monkeypatch.setattr(module, '_run_allure_suite', _allure)
    monkeypatch.setattr(module, 'finalize_evidence_run', _finalize)
    return calls


# ============================================================================
# Tests
# ============================================================================


def test_load_suite_runtime_env_defaults_python_no_bytecode_when_unset(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    ensure_calls = []

    monkeypatch.setattr(
        module,
        'load_runtime_env',
        lambda **kwargs: (
            {
                **dict(kwargs['base_env']),
                'BASE': '1',
            },
            tmp_path / '.env.local',
        ),
    )
    monkeypatch.setattr(
        module,
        'ensure_duckdb_path',
        lambda env, root: ensure_calls.append((dict(env), root)),
    )

    env = {'EXISTING': '1'}

    module._load_suite_runtime_env(
        TestNamespace(
            env_file=None,
            no_env_file=False,
            verbose_output=False,
        ),
        tmp_path,
        env,
        _evidence(tmp_path),
    )

    assert env['BASE'] == '1'
    assert env['EXISTING'] == '1'
    assert env['PYTHONDONTWRITEBYTECODE'] == '1'
    assert ensure_calls == [(dict(env), tmp_path)]


def test_load_suite_runtime_env_preserves_explicit_python_no_bytecode_value(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        module,
        'load_runtime_env',
        lambda **kwargs: (
            {
                **dict(kwargs['base_env']),
                'PYTHONDONTWRITEBYTECODE': '0',
            },
            tmp_path / '.env.local',
        ),
    )
    monkeypatch.setattr(module, 'ensure_duckdb_path', lambda env, root: None)

    env = {'EXISTING': '1'}

    module._load_suite_runtime_env(
        TestNamespace(
            env_file=None,
            no_env_file=False,
            verbose_output=False,
        ),
        tmp_path,
        env,
        _evidence(tmp_path),
    )

    assert env['EXISTING'] == '1'
    assert env['PYTHONDONTWRITEBYTECODE'] == '0'


def test_run_test_suite_generates_allure_when_pytest_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = _patch_run_test_suite_common(
        monkeypatch,
        tmp_path,
        pytest_exit_code=7,
        coverage_exit_code=0,
        allure_exit_code=0,
    )

    exit_code = module._run_test_suite(_runner_args(), [])  # noqa: SLF001

    assert exit_code == 7
    assert calls['coverage'] == 0
    assert calls['allure'] == 1
    assert calls['finalize'] == [
        {'exit_code': 7, 'extra': {'report_dir': str(tmp_path / 'reports')}}
    ]


def test_run_test_suite_generates_allure_when_coverage_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = _patch_run_test_suite_common(
        monkeypatch,
        tmp_path,
        pytest_exit_code=0,
        coverage_exit_code=9,
        allure_exit_code=0,
    )

    exit_code = module._run_test_suite(_runner_args(), [])  # noqa: SLF001

    assert exit_code == 9
    assert calls['coverage'] == 1
    assert calls['allure'] == 1


def test_resolve_allure_command_from_tools_uses_natural_version_order(
    tmp_path: Path,
) -> None:
    old_cli = _write_empty_file(tmp_path / 'tools' / 'allure' / '2.9.0' / 'bin' / 'allure')
    new_cli = _write_empty_file(tmp_path / 'var' / 'tools' / 'allure' / '2.40.0' / 'bin' / 'allure')

    assert old_cli.exists()
    assert module._resolve_allure_command_from_tools(tmp_path) == [str(new_cli)]


def test_resolve_allure_command_from_tools_prefers_var_tool_on_equal_version(
    tmp_path: Path,
) -> None:
    _write_empty_file(tmp_path / 'tools' / 'allure' / '2.40.0' / 'bin' / 'allure')
    local_cli = _write_empty_file(
        tmp_path / 'var' / 'tools' / 'allure' / '2.40.0' / 'bin' / 'allure'
    )

    assert module._resolve_allure_command_from_tools(tmp_path) == [str(local_cli)]


def test_allure_tool_candidates_prefer_windows_batch_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    tools_root = tmp_path / 'var' / 'tools' / 'allure'
    _write_empty_file(tools_root / '2.40.0' / 'bin' / 'allure')
    batch_cli = _write_empty_file(tools_root / '2.40.0' / 'bin' / 'allure.bat')
    monkeypatch.setattr(module.platform, 'system', lambda: 'Windows')

    assert module._allure_tool_candidates(tools_root) == [batch_cli]


def test_run_allure_report_disables_analytics_by_default(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    def _command_runner(
        command: list,
        env: dict,
        cwd: Path,
        evidence: TestNamespace,
    ) -> int:
        captured['command'] = list(command)
        captured['env'] = dict(env)
        captured['cwd'] = cwd
        captured['evidence'] = evidence
        return 0

    monkeypatch.setattr(module, '_resolve_allure_command', lambda _root: ['allure'])
    env = {}
    args = TestNamespace(
        allure_results_dir='results',
        allure_report_dir='report',
        allure_single_file=True,
    )

    exit_code = module._run_allure_report(
        args,
        env,
        tmp_path,
        _evidence(tmp_path),
        command_runner=_command_runner,
    )

    assert exit_code == 0
    assert env['ALLURE_NO_ANALYTICS'] == '1'
    assert captured['env']['ALLURE_NO_ANALYTICS'] == '1'
    assert captured['command'] == [
        'allure',
        'generate',
        'results',
        '-o',
        'report',
        '--clean',
        '--single-file',
    ]


def test_run_allure_report_preserves_explicit_analytics_setting(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    def _command_runner(
        _command: list,
        env: dict,
        _cwd: Path,
        _evidence: TestNamespace,
    ) -> int:
        captured['env'] = dict(env)
        return 0

    monkeypatch.setattr(module, '_resolve_allure_command', lambda _root: ['allure'])
    env = {'ALLURE_NO_ANALYTICS': '0'}
    args = TestNamespace(
        allure_results_dir='results',
        allure_report_dir='report',
        allure_single_file=False,
    )

    exit_code = module._run_allure_report(
        args,
        env,
        tmp_path,
        _evidence(tmp_path),
        command_runner=_command_runner,
    )

    assert exit_code == 0
    assert env['ALLURE_NO_ANALYTICS'] == '0'
    assert captured['env']['ALLURE_NO_ANALYTICS'] == '0'
