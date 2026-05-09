"""Tests for di-effect-cli output helpers."""

# ============================================================================
# Imports
# ============================================================================

import datetime
import importlib
import os
from io import StringIO
from typing import NoReturn

import pytest

import di_effect_cli as cli_module
import di_effect_tooling.cli.reporting.output as output_module
from tests._json import parse_json_mapping_text

# ============================================================================
# Private Helpers
# ============================================================================


def _reload_output() -> object:
    return importlib.reload(output_module)


# ============================================================================
# Tests
# ============================================================================


def test_cli_package_reload() -> None:
    module = importlib.reload(cli_module)
    assert not hasattr(module, '__all__')


def test_configure_logging_toggles_env(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.delenv(module.LOG_JSON_ENV, raising=False)
    module.configure_logging(True)
    assert os.environ.get(module.LOG_JSON_ENV) == '1'
    module.configure_logging(False)
    assert module.LOG_JSON_ENV not in os.environ


def test_emit_line_plain(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.delenv(module.LOG_JSON_ENV, raising=False)
    buffer = StringIO()
    module.emit_line('hello', stream=buffer, end='\n')
    assert buffer.getvalue() == 'hello\n'


def test_emit_line_writes_to_file(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.delenv(module.LOG_JSON_ENV, raising=False)
    buffer = StringIO()
    module.emit_line('hello', file=buffer)
    assert buffer.getvalue() == 'hello\n'


def test_emit_line_json(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.setenv(module.LOG_JSON_ENV, '1')
    buffer = StringIO()
    module.emit_line('hello', stream=buffer, end='', level='warning', user='alice')
    payload = parse_json_mapping_text(buffer.getvalue())
    assert payload['message'] == 'hello'
    assert payload['level'] == 'warning'
    assert payload['user'] == 'alice'


def test_is_log_json_parses_env(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.setenv(module.LOG_JSON_ENV, ' TrUe ')
    assert module.is_log_json() is True
    monkeypatch.setenv(module.LOG_JSON_ENV, 'maybe')
    assert module.is_log_json() is False


def test_is_log_json_handles_config_error(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()

    def boom(*_args: object, **_kwargs: object) -> NoReturn:
        raise module.ConfigError('bad')

    monkeypatch.setattr(module, 'get_env_bool', boom)
    assert module.is_log_json() is False


def test_emit_line_uses_output_when_no_stream(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    calls = []

    class StubOutput:
        def log(self, level: object, message: object, **fields: object) -> None:
            calls.append((level, message, fields))

    def get_output() -> object:
        return StubOutput()

    monkeypatch.setattr(module, '_get_output', get_output)
    module.emit_line('hello', user='alice')
    assert calls == [('info', 'hello', {'user': 'alice'})]


def test_emit_line_multiline_defaults_to_stdout(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _reload_output()
    monkeypatch.delenv(module.LOG_JSON_ENV, raising=False)

    def _unexpected_output() -> NoReturn:
        raise AssertionError('should not use ConsoleOutput for plain multiline reports')

    monkeypatch.setattr(module, '_get_output', _unexpected_output)
    module.emit_line('line one\nline two')
    captured = capsys.readouterr()
    assert captured.out == 'line one\nline two\n'
    assert captured.err == ''


def test_emit_line_multiline_json_still_uses_output(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.setenv(module.LOG_JSON_ENV, '1')
    calls = []

    class StubOutput:
        def log(self, level: object, message: object, **fields: object) -> None:
            calls.append((level, message, fields))

    def get_output() -> object:
        return StubOutput()

    monkeypatch.setattr(module, '_get_output', get_output)
    module.emit_line('line one\nline two')
    assert calls == [('info', 'line one\nline two', {})]


def test_emit_uses_output_when_no_stream(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    calls = []

    class StubOutput:
        def log(self, level: object, message: object, **fields: object) -> None:
            calls.append((level, message, fields))

    def get_output() -> object:
        return StubOutput()

    monkeypatch.setattr(module, '_get_output', get_output)
    module.emit('hello', user='alice')
    assert calls == [('info', 'hello', {'user': 'alice'})]


def test_emit_writes_json_to_stream(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.setenv(module.LOG_JSON_ENV, '1')
    buffer = StringIO()
    module.emit('hello', stream=buffer, level='warning', user='alice')
    payload = parse_json_mapping_text(buffer.getvalue())
    assert payload['message'] == 'hello'
    assert payload['level'] == 'warning'
    assert payload['user'] == 'alice'


def test_emit_line_no_flush(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()

    class Buffer:
        def __init__(self) -> None:
            self.data = ''
            self.flushed = False

        def write(self, data: object) -> None:
            self.data += data

        def flush(self) -> None:
            self.flushed = True

    buffer = Buffer()
    module.emit_line('hi', stream=buffer, end='!', flush=False)
    assert buffer.data.endswith('!')
    assert buffer.flushed is False


def test_emit_report_plain(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.delenv(module.LOG_JSON_ENV, raising=False)
    buffer = StringIO()
    module.emit_report(
        'line one\nline two',
        stream=buffer,
        report_type='sample_report',
        report_title='Sample Report',
        report_sections=[{'title': 'Summary'}],
    )
    assert buffer.getvalue() == 'line one\nline two\n'


def test_emit_report_json(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.setenv(module.LOG_JSON_ENV, '1')
    buffer = StringIO()
    module.emit_report(
        'line one\nline two',
        stream=buffer,
        level='warning',
        report_type='sample_report',
        report_title='Sample Report',
        report_sections=[{'title': 'Summary'}],
    )
    payload = parse_json_mapping_text(buffer.getvalue())
    assert payload['message'] == 'line one\nline two'
    assert payload['level'] == 'warning'
    assert payload['report_type'] == 'sample_report'
    assert payload['report_title'] == 'Sample Report'
    assert payload['report_sections'] == [{'title': 'Summary'}]


def test_emit_report_json_includes_structured_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.setenv(module.LOG_JSON_ENV, '1')
    buffer = StringIO()
    module.emit_report(
        'line one\nline two',
        stream=buffer,
        level='warning',
        report_type='demo_report',
        report_title='Demo Report',
        report_sections=[{'title': 'Summary', 'body': ['line one']}],
    )
    payload = parse_json_mapping_text(buffer.getvalue())
    assert payload['message'] == 'line one\nline two'
    assert payload['level'] == 'warning'
    assert payload['report_type'] == 'demo_report'
    assert payload['report_title'] == 'Demo Report'
    assert payload['report_sections'] == [{'title': 'Summary', 'body': ['line one']}]


def test_emit_passthrough_bypasses_json_wrapping(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.setenv(module.LOG_JSON_ENV, '1')
    buffer = StringIO()
    module.emit_passthrough('line one\nline two', stream=buffer)
    assert buffer.getvalue() == 'line one\nline two\n'


def test_emit_json_document_bypasses_json_wrapping(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.setenv(module.LOG_JSON_ENV, '1')
    buffer = StringIO()
    module.emit_json_document({'b': 2, 'a': 1}, stream=buffer)
    assert buffer.getvalue() == '{\n  "a": 1,\n  "b": 2\n}\n'


def test_emit_line_ignores_invalid_stream_error(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()

    class BadStream:
        def write(self, _data: object) -> NoReturn:
            raise OSError(22, 'Invalid argument')

        def flush(self) -> NoReturn:
            raise OSError(22, 'Invalid argument')

    module.emit_line('hi', stream=BadStream())


def test_get_output_caches_instance(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    created = []

    class StubOutput:
        def __init__(self, name: object, json_output: object) -> None:
            created.append((name, json_output))

        def log(self, level: object, message: object, **fields: object) -> None:
            pass

    monkeypatch.setattr(module, 'ConsoleOutput', StubOutput)

    def is_log_json() -> bool:
        return False

    monkeypatch.setattr(module, 'is_log_json', is_log_json)
    module._reset_output()
    first = module._get_output()
    second = module._get_output()
    assert first is second
    assert created == [(module._OUTPUT_NAME, False)]


def test_format_log_message_plain_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.delenv(module.LOG_JSON_ENV, raising=False)
    buffer = StringIO()
    module.emit_line('hello', stream=buffer, user='alice', count=2)
    assert buffer.getvalue() == 'hello user=alice count=2\n'


def test_format_log_message_formats_placeholder(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.delenv(module.LOG_JSON_ENV, raising=False)
    buffer = StringIO()
    module.emit_line('hello {user}', stream=buffer, user='bob')
    assert buffer.getvalue() == 'hello bob\n'


def test_format_log_message_fallback_on_format_error(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.delenv(module.LOG_JSON_ENV, raising=False)
    buffer = StringIO()
    module.emit_line('hello {user}', stream=buffer, name='bob')
    assert buffer.getvalue() == 'hello {user} name=bob\n'


def test_format_log_message_json_encodes_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.setenv(module.LOG_JSON_ENV, '1')
    when = datetime.date(2025, 1, 1)
    buffer = StringIO()
    module.emit_line('hi', stream=buffer, level='debug', when=when)
    payload = parse_json_mapping_text(buffer.getvalue())
    assert payload['message'] == 'hi'
    assert payload['level'] == 'debug'
    assert payload['when'] == '2025-01-01'
    assert 'ts' in payload


def test_suppress_output_silences_governed_emitters(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    calls = []
    buffer = StringIO()

    class StubOutput:
        def log(self, level: object, message: object, **fields: object) -> None:
            calls.append((level, message, fields))

    def get_output() -> object:
        return StubOutput()

    monkeypatch.setattr(module, '_get_output', get_output)
    with module.suppress_output():
        module.emit('hello', user='alice')
        module.emit_line('world', user='bob')
        module.emit_report('report body', stream=buffer)

    assert calls == []
    assert buffer.getvalue() == ''


def test_suppress_output_keeps_passthrough_emitters(monkeypatch: pytest.MonkeyPatch) -> None:
    module = _reload_output()
    monkeypatch.setenv(module.LOG_JSON_ENV, '1')
    buffer = StringIO()

    with module.suppress_output():
        module.emit_passthrough('raw payload', stream=buffer)
        module.emit_json_document({'a': 1}, stream=buffer)

    assert buffer.getvalue() == 'raw payload\n{\n  "a": 1\n}\n'
