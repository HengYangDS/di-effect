"""Tests for di-effect-cli runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import NoReturn

import pytest

import di_effect_tooling.cli.metadata.package as package_metadata_records_module
import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.cli.runtime_support.entrypoint as runtime_module
from di_effect_tooling.cli.runtime_support.entrypoint import click
from tests._json import parse_json_mapping_text

# ============================================================================
# Tests
# ============================================================================


def test_debug_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(runtime_module.DEBUG_ENV, '1')
    assert runtime_module.debug_enabled() is True
    monkeypatch.setenv(runtime_module.DEBUG_ENV, '0')
    assert runtime_module.debug_enabled() is False
    monkeypatch.setenv(runtime_module.DEBUG_ENV, 'maybe')
    assert runtime_module.debug_enabled() is False


def test_evidence_pointer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(runtime_module.EVIDENCE_LOG_ENV, 'log-path')
    monkeypatch.delenv(runtime_module.EVIDENCE_DIR_ENV, raising=False)
    assert runtime_module.evidence_pointer() == 'log-path'
    monkeypatch.delenv(runtime_module.EVIDENCE_LOG_ENV, raising=False)
    monkeypatch.setenv(runtime_module.EVIDENCE_DIR_ENV, 'dir-path')
    assert runtime_module.evidence_pointer() == 'dir-path'
    monkeypatch.delenv(runtime_module.EVIDENCE_DIR_ENV, raising=False)
    assert runtime_module.evidence_pointer() is None


def test_report_cli_error_json(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv(output_module.LOG_JSON_ENV, '1')
    exit_code = runtime_module.report_cli_error(
        'boom', exit_code=7, hint='hint', evidence='evidence'
    )
    captured = capsys.readouterr().err.strip()
    payload = parse_json_mapping_text(captured)
    assert exit_code == 7
    assert payload['message'] == 'boom'
    assert payload['level'] == 'error'
    assert payload['exit_code'] == 7
    assert payload['hint'] == 'hint'
    assert payload['evidence'] == 'evidence'


def test_report_cli_error_json_uses_env_evidence(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv(output_module.LOG_JSON_ENV, '1')
    monkeypatch.delenv(runtime_module.EVIDENCE_LOG_ENV, raising=False)
    monkeypatch.setenv(runtime_module.EVIDENCE_DIR_ENV, 'dir-path')
    runtime_module.report_cli_error('boom')
    payload = parse_json_mapping_text(capsys.readouterr().err.strip())
    assert payload['evidence'] == 'dir-path'


def test_report_cli_error_plain(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    exit_code = runtime_module.report_cli_error('oops', hint='try again', evidence='log')
    captured = capsys.readouterr().err
    assert exit_code == 1
    assert 'Error' in captured
    assert 'Summary' in captured
    assert 'Message' in captured
    assert 'oops' in captured
    assert 'Hint' in captured
    assert 'try again' in captured
    assert 'Evidence' in captured
    assert 'log' in captured


def test_runtime_defers_click_and_typer_imports_until_used() -> None:
    real_import_module = importlib.import_module
    calls = []

    class _FakeClickException(Exception):
        exit_code = 1

        def show(self) -> None:
            return None

    class _FakeClickExit(Exception):
        def __init__(self, code: int = 0) -> None:
            self.exit_code = code

    class _FakeTyper:
        Typer = object

    class _FakeClick:
        ClickException = _FakeClickException

        class exceptions:
            Exit = _FakeClickExit

    def _tracking_import(name: str, package: object = None) -> object:
        if name == 'click':
            calls.append(name)
            return _FakeClick
        if name == 'typer':
            calls.append(name)
            return _FakeTyper
        return real_import_module(name, package)

    importlib.import_module = _tracking_import
    try:
        reloaded = importlib.reload(runtime_module)
        assert calls == []
        assert reloaded.click.ClickException is _FakeClickException
        assert calls == ['click']
        assert reloaded.typer.Typer is object
        assert calls == ['click', 'typer']
    finally:
        importlib.import_module = real_import_module
        importlib.reload(runtime_module)


def test_package_metadata_records_import_does_not_require_cli_frameworks() -> None:
    real_import_module = importlib.import_module
    calls = []

    def _tracking_import(name: str, package: object = None) -> object:
        if name in {'click', 'typer'}:
            calls.append(name)
            message = f'unexpected CLI framework import: {name}'
            raise AssertionError(message)
        return real_import_module(name, package)

    importlib.import_module = _tracking_import
    try:
        importlib.reload(runtime_module)
        importlib.reload(package_metadata_records_module)
        assert calls == []
    finally:
        importlib.import_module = real_import_module
        importlib.reload(runtime_module)
        importlib.reload(package_metadata_records_module)


def test_run_app_handles_cli_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)

    def app(standalone_mode: object = False) -> NoReturn:
        raise runtime_module.CLIError('bad', exit_code=5)

    assert runtime_module.run_app(app) == 5


def test_run_app_returns_zero() -> None:
    def app(standalone_mode: object = False) -> None:
        return None

    assert runtime_module.run_app(app) == 0


def test_run_typer_app_projects_test_argv(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runtime_module.sys, 'argv', ['di-effect'])
    captured = []

    def app(standalone_mode: object = False) -> int:
        captured.append(tuple(runtime_module.sys.argv))
        return 7

    assert runtime_module.run_typer_app(app, ['--demo']) == 7
    assert captured == [('di-effect', '--demo')]
    assert runtime_module.sys.argv == ['di-effect']


def test_evidence_pointer_prefers_log_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(runtime_module.EVIDENCE_LOG_ENV, 'log-path')
    monkeypatch.setenv(runtime_module.EVIDENCE_DIR_ENV, 'dir-path')
    assert runtime_module.evidence_pointer() == 'log-path'


def test_report_cli_error_uses_env_evidence(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setenv(runtime_module.EVIDENCE_LOG_ENV, 'log-path')
    runtime_module.report_cli_error('oops')
    captured = capsys.readouterr().err
    assert 'Evidence' in captured
    assert 'log-path' in captured


def test_run_app_handles_click_exception(capsys: pytest.CaptureFixture[str]) -> None:
    def app(standalone_mode: object = False) -> NoReturn:
        raise click.ClickException('bad')

    assert runtime_module.run_app(app) == 1
    assert 'bad' in capsys.readouterr().err


def test_run_app_handles_click_exit() -> None:
    def app(standalone_mode: object = False) -> NoReturn:
        raise click.exceptions.Exit(code=2)

    assert runtime_module.run_app(app) == 2


def test_run_app_handles_keyboard_interrupt(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)

    def app(standalone_mode: object = False) -> NoReturn:
        raise KeyboardInterrupt

    assert runtime_module.run_app(app) == 130
    assert 'Interrupted.' in capsys.readouterr().err


def test_run_app_handles_system_exit_none() -> None:
    def app(standalone_mode: object = False) -> NoReturn:
        raise SystemExit

    assert runtime_module.run_app(app) == 0


def test_run_app_handles_system_exit_non_int(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)

    def app(standalone_mode: object = False) -> NoReturn:
        raise SystemExit('bad')

    assert runtime_module.run_app(app) == 1
    captured = capsys.readouterr().err
    assert 'Summary' in captured
    assert 'bad' in captured


def test_run_app_reraises_in_debug(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(runtime_module.DEBUG_ENV, '1')

    def app(standalone_mode: object = False) -> NoReturn:
        raise ValueError('boom')

    with pytest.raises(ValueError):
        runtime_module.run_app(app)


def test_run_app_reports_exception_when_not_debug(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv(runtime_module.DEBUG_ENV, raising=False)
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)

    def app(standalone_mode: object = False) -> NoReturn:
        raise ValueError('boom')

    assert runtime_module.run_app(app) == 1
    captured = capsys.readouterr().err
    assert 'Summary' in captured
    assert 'boom' in captured
