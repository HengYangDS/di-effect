"""Tests for di-effect-cli output helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from io import StringIO

import di_effect_cli.output as output_module

# ============================================================================
# Tests
# ============================================================================


def test_configure_logging_toggles_env(monkeypatch):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    output_module.configure_logging(True)
    assert os.environ.get(output_module.LOG_JSON_ENV) == '1'
    output_module.configure_logging(False)
    assert output_module.LOG_JSON_ENV not in os.environ


def test_emit_line_plain(monkeypatch):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    buffer = StringIO()
    output_module.emit_line('hello', stream=buffer, end='\n')
    assert buffer.getvalue() == 'hello\n'


def test_emit_line_json(monkeypatch):
    monkeypatch.setenv(output_module.LOG_JSON_ENV, '1')
    buffer = StringIO()
    output_module.emit_line('hello', stream=buffer, end='', level='warning', user='alice')
    payload = json.loads(buffer.getvalue())
    assert payload['message'] == 'hello'
    assert payload['level'] == 'warning'
    assert payload['user'] == 'alice'
