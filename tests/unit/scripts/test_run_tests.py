"""Tests for run_tests helpers."""

from pathlib import Path
from types import SimpleNamespace

from di_effect_stdlib.config.loaders.files import write_toml_mapping
from scripts.run import run_tests


def test_resolve_allure_command_prefers_existing_env_path(tmp_path: Path, monkeypatch):
    binary = tmp_path / 'allure'
    binary.write_text('', encoding='utf-8')
    monkeypatch.setenv('ALLURE_BIN', str(binary))
    monkeypatch.setattr(run_tests, 'find_executable', lambda _name: None)

    command = run_tests._resolve_allure_command(tmp_path)  # noqa: SLF001

    assert command == [str(binary.resolve())]


def test_resolve_allure_command_resolves_env_command_name(tmp_path: Path, monkeypatch):
    monkeypatch.setenv('ALLURE_BIN', 'allure-custom')
    monkeypatch.setattr(
        run_tests,
        'find_executable',
        lambda name: str(tmp_path / name) if name == 'allure-custom' else None,
    )

    command = run_tests._resolve_allure_command(tmp_path)  # noqa: SLF001

    assert command == [str((tmp_path / 'allure-custom').resolve())]


def test_apply_basetemp_uses_report_root_when_not_windows(monkeypatch, tmp_path: Path):
    args = SimpleNamespace(basetemp=None)
    report_root = tmp_path / 'reports'
    monkeypatch.setattr(run_tests.platform, 'system', lambda: 'Linux')
    monkeypatch.setattr(run_tests.os, 'getpid', lambda: 321)

    resolved = run_tests._apply_basetemp(args, report_root, ['tests/unit'])  # noqa: SLF001

    assert resolved == ['--basetemp', str(report_root / 'pytest-temp' / '321'), 'tests/unit']
    assert (report_root / 'pytest-temp').is_dir()


def test_apply_basetemp_defers_to_pytest_default_on_windows(monkeypatch, tmp_path: Path):
    args = SimpleNamespace(basetemp=None)
    report_root = tmp_path / 'reports'
    monkeypatch.setattr(run_tests.platform, 'system', lambda: 'Windows')

    resolved = run_tests._apply_basetemp(args, report_root, ['tests/unit'])  # noqa: SLF001

    assert resolved == ['tests/unit']
    assert not report_root.exists()


def test_apply_basetemp_keeps_explicit_override_on_windows(monkeypatch, tmp_path: Path):
    basetemp = tmp_path / 'manual' / 'pytest-base'
    args = SimpleNamespace(basetemp=str(basetemp))
    monkeypatch.setattr(run_tests.platform, 'system', lambda: 'Windows')

    resolved = run_tests._apply_basetemp(args, tmp_path / 'reports', ['tests/unit'])  # noqa: SLF001

    assert resolved == ['--basetemp', str(basetemp), 'tests/unit']
    assert basetemp.parent.is_dir()


def test_load_pytest_addopts_uses_test_runtime_policy(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'pytest': {'ini_options': {'addopts': '-q --cov=di_effect_core'}}}},
    )

    addopts = run_tests._load_pytest_addopts(tmp_path)  # noqa: SLF001

    assert addopts == '-q --cov=di_effect_core'


def test_load_cov_config_uses_test_runtime_policy(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'coverage': {'report': {'fail_under': 95, 'precision': 2}}}},
    )

    resolved = run_tests._load_cov_config(tmp_path)  # noqa: SLF001

    assert resolved == (95.0, 2)
