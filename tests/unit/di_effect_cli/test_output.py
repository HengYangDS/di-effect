"""Tests for di-effect-cli output helpers."""

# ============================================================================
# Imports
# ============================================================================

import datetime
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


def test_is_log_json_parses_env(monkeypatch):
    monkeypatch.setenv(output_module.LOG_JSON_ENV, ' TrUe ')
    assert output_module.is_log_json() is True
    monkeypatch.setenv(output_module.LOG_JSON_ENV, 'maybe')
    assert output_module.is_log_json() is False


def test_format_log_message_plain_fields(monkeypatch):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    rendered = output_module.format_log_message('hello', user='alice', count=2)
    assert rendered == 'hello user=alice count=2'


def test_format_log_message_formats_placeholder(monkeypatch):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    rendered = output_module.format_log_message('hello {user}', user='bob')
    assert rendered == 'hello bob'


def test_format_log_message_fallback_on_format_error(monkeypatch):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    rendered = output_module.format_log_message('hello {user}', name='bob')
    assert rendered == 'hello {user} name=bob'


def test_format_log_message_json_encodes_fields(monkeypatch):
    monkeypatch.setenv(output_module.LOG_JSON_ENV, '1')
    when = datetime.date(2025, 1, 1)
    payload = json.loads(output_module.format_log_message('hi', level='debug', when=when))
    assert payload['message'] == 'hi'
    assert payload['level'] == 'debug'
    assert payload['when'] == '2025-01-01'
    assert 'ts' in payload
