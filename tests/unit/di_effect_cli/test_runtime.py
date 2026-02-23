"""Tests for di-effect-cli runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

import json

import di_effect_cli.output as output_module
import di_effect_cli.runtime as runtime_module

# ============================================================================
# Tests
# ============================================================================


def test_debug_enabled(monkeypatch):
    monkeypatch.setenv(runtime_module.DEBUG_ENV, '1')
    assert runtime_module.debug_enabled() is True
    monkeypatch.setenv(runtime_module.DEBUG_ENV, '0')
    assert runtime_module.debug_enabled() is False


def test_evidence_pointer(monkeypatch):
    monkeypatch.setenv(runtime_module.EVIDENCE_LOG_ENV, 'log-path')
    monkeypatch.delenv(runtime_module.EVIDENCE_DIR_ENV, raising=False)
    assert runtime_module.evidence_pointer() == 'log-path'
    monkeypatch.delenv(runtime_module.EVIDENCE_LOG_ENV, raising=False)
    monkeypatch.setenv(runtime_module.EVIDENCE_DIR_ENV, 'dir-path')
    assert runtime_module.evidence_pointer() == 'dir-path'


def test_report_cli_error_json(monkeypatch, capsys):
    monkeypatch.setenv(output_module.LOG_JSON_ENV, '1')
    exit_code = runtime_module.report_cli_error(
        'boom', exit_code=7, hint='hint', evidence='evidence'
    )
    captured = capsys.readouterr().err.strip()
    payload = json.loads(captured)
    assert exit_code == 7
    assert payload['message'] == 'boom'
    assert payload['level'] == 'error'
    assert payload['exit_code'] == 7
    assert payload['hint'] == 'hint'
    assert payload['evidence'] == 'evidence'


def test_report_cli_error_plain(monkeypatch, capsys):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    exit_code = runtime_module.report_cli_error('oops', hint='try again', evidence='log')
    captured = capsys.readouterr().err
    assert exit_code == 1
    assert 'ERROR: oops' in captured
    assert 'Hint: try again' in captured
    assert 'Evidence: log' in captured


def test_run_app_handles_cli_error(monkeypatch):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)

    def app(standalone_mode=False):
        raise runtime_module.CLIError('bad', exit_code=5)

    assert runtime_module.run_app(app) == 5


def test_run_app_returns_zero():
    def app(standalone_mode=False):
        return None

    assert runtime_module.run_app(app) == 0
