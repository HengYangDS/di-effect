"""Tests for portable Allure CLI resolution."""

from pathlib import Path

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
