"""Tests for logging output helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import logging
from types import SimpleNamespace

import di_effect_stdlib.logging.core as logging_core
import di_effect_stdlib.logging.formatting as logging_formatting
import di_effect_stdlib.logging.output as logging_output
from tests._json import parse_json_mapping_text

# ============================================================================
# Tests
# ============================================================================


def test_resolve_json_output_env(monkeypatch):
    monkeypatch.setenv(logging_output._LOG_JSON_ENV, '1')
    assert logging_output._resolve_json_output(None) is True

    monkeypatch.setenv(logging_output._LOG_JSON_ENV, '0')
    assert logging_output._resolve_json_output(None) is False
    assert logging_output._resolve_json_output(True) is True
    assert logging_output._resolve_json_output(False) is False


def test_normalize_level_defaults():
    assert logging_output._normalize_level('') == logging_output._DEFAULT_LEVEL
    assert logging_output._normalize_level('warning') == 'WARNING'


def test_format_message_and_fields():
    assert logging_formatting.format_message('Hello {name}', {'name': 'Ada'}) == 'Hello Ada'
    fallback = logging_formatting.format_message('Hello {name', {'name': 'Ada'})
    assert fallback.endswith('name=Ada')


def test_format_json_message_payload():
    payload = parse_json_mapping_text(
        logging_formatting.format_json_message('hello', 'info', {'count': 2})
    )
    assert payload['level'] == 'info'
    assert payload['message'] == 'hello'
    assert payload['count'] == 2
    assert 'ts' in payload


def test_configure_stdlib_logging_fallback(monkeypatch):
    calls = {}

    def fake_basic_config(**kwargs):
        calls['kwargs'] = kwargs

    monkeypatch.setattr(logging, 'basicConfig', fake_basic_config)
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: False)
    logging_output._configure_stdlib_logging('INFO')
    assert calls['kwargs']['level'] == logging_output._level_to_int('INFO')
    assert calls['kwargs']['format'] == '%(message)s'
    assert isinstance(calls['kwargs']['handlers'][0], logging_output._SafeStreamHandler)


def test_configure_stdlib_logging_rich(monkeypatch):
    calls = {}

    class RichHandler:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    def fake_basic_config(**kwargs):
        calls['kwargs'] = kwargs

    monkeypatch.setattr(logging, 'basicConfig', fake_basic_config)
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)
    monkeypatch.setattr(logging_output, '_is_rich_disabled', lambda: False)
    monkeypatch.setattr(logging_output, '_stream_is_tty', lambda stream: True)
    monkeypatch.setattr(
        logging_output.importlib,
        'import_module',
        lambda name: SimpleNamespace(RichHandler=RichHandler),
    )
    logging_output._configure_stdlib_logging('WARNING')
    assert calls['kwargs']['level'] == logging_output._level_to_int('WARNING')
    assert calls['kwargs']['handlers']


def test_configure_stdlib_logging_rich_disabled_falls_back(monkeypatch):
    calls = {}

    def fake_basic_config(**kwargs):
        calls['kwargs'] = kwargs

    monkeypatch.setattr(logging, 'basicConfig', fake_basic_config)
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)
    monkeypatch.setattr(logging_output, '_is_rich_disabled', lambda: True)
    monkeypatch.setattr(logging_output, '_stream_is_tty', lambda stream: True)
    monkeypatch.setattr(
        logging_output.importlib,
        'import_module',
        lambda name: SimpleNamespace(RichHandler=object()),
    )
    logging_output._configure_stdlib_logging('WARNING')
    assert calls['kwargs']['level'] == logging_output._level_to_int('WARNING')
    assert isinstance(calls['kwargs']['handlers'][0], logging_output._SafeStreamHandler)


def test_configure_stdlib_logging_non_tty_falls_back(monkeypatch):
    calls = {}

    def fake_basic_config(**kwargs):
        calls['kwargs'] = kwargs

    monkeypatch.setattr(logging, 'basicConfig', fake_basic_config)
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)
    monkeypatch.setattr(logging_output, '_is_rich_disabled', lambda: False)
    monkeypatch.setattr(logging_output, '_stream_is_tty', lambda stream: False)
    monkeypatch.setattr(
        logging_output.importlib,
        'import_module',
        lambda name: SimpleNamespace(RichHandler=object()),
    )
    logging_output._configure_stdlib_logging('WARNING')
    assert calls['kwargs']['level'] == logging_output._level_to_int('WARNING')
    assert isinstance(calls['kwargs']['handlers'][0], logging_output._SafeStreamHandler)


def test_configure_output_structlog_path(monkeypatch):
    logging_output._CONFIGURED['value'] = False
    monkeypatch.setattr(logging_output, '_STRUCTLOG', SimpleNamespace(available=True))
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)
    called = {}

    def fake_configure(log_level, json_output, pretty, stream):
        called['args'] = (log_level, json_output, pretty, stream)

    monkeypatch.setattr(logging_core, 'configure', fake_configure)
    logging_output._configure_output('error', json_output=True, pretty=False)
    assert called['args'][:3] == ('ERROR', True, False)
    assert logging_output._CONFIGURED['value'] is True


def test_configure_output_structlog_failure_falls_back(monkeypatch):
    logging_output._CONFIGURED['value'] = False
    monkeypatch.setattr(logging_output, '_STRUCTLOG', SimpleNamespace(available=True))
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)

    def _raise(*_args, **_kwargs):
        raise RuntimeError('boom')

    monkeypatch.setattr(logging_core, 'configure', _raise)

    called = {}

    def fake_configure_stdlib(level, stream=None):
        called['level'] = level
        called['stream'] = stream

    monkeypatch.setattr(logging_output, '_configure_stdlib_logging', fake_configure_stdlib)
    logging_output._configure_output('info', json_output=False, pretty=False)
    assert called['level'] == 'INFO'
    assert logging_output._CONFIGURED['value'] is True


def test_configure_output_fallback(monkeypatch):
    logging_output._CONFIGURED['value'] = False
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: False)
    called = {}

    def fake_configure_stdlib(level, stream=None):
        called['level'] = level
        called['stream'] = stream

    monkeypatch.setattr(logging_output, '_configure_stdlib_logging', fake_configure_stdlib)
    logging_output._configure_output('info', json_output=False, pretty=False)
    assert called['level'] == 'INFO'


def test_console_output_init_sets_flags(monkeypatch):
    logger = logging.Logger('test-output')
    monkeypatch.setattr(logging_output, '_configure_output', lambda *args, **kwargs: None)
    monkeypatch.setattr(logging_output, '_get_logger', lambda name: logger)
    monkeypatch.setattr(logging_output, '_resolve_json_output', lambda value: True)

    output = logging_output.ConsoleOutput()
    assert output._json_output is True
    assert output._is_structlog is False


def test_console_output_log_structlog_fallback():
    class StructLogger:
        def __init__(self):
            self.calls = []

        def info(self, message, **fields):
            self.calls.append(('info', message, fields))

    logger = StructLogger()
    output = logging_output.ConsoleOutput.__new__(logging_output.ConsoleOutput)
    output._logger = logger
    output._json_output = False
    output._is_structlog = True

    output.log('warning', 'hello', count=1)
    assert logger.calls == [('info', 'hello', {'count': 1})]


def test_console_output_log_json_and_format():
    class CaptureLogger(logging.Logger):
        def __init__(self):
            super().__init__('capture')
            self.calls = []

        def log(self, level, msg, *args, **kwargs):
            self.calls.append((level, msg))

    logger = CaptureLogger()
    output = logging_output.ConsoleOutput.__new__(logging_output.ConsoleOutput)
    output._logger = logger
    output._json_output = True
    output._is_structlog = False

    output.log('info', 'hello', count=1)
    payload = parse_json_mapping_text(logger.calls[-1][1])
    assert payload['message'] == 'hello'
    assert payload['count'] == 1

    output._json_output = False
    output.log('info', 'hi {name}', name='Ada')
    assert logger.calls[-1][1] == 'hi Ada'


def test_configure_stdlib_logging_import_error(monkeypatch):
    calls = {}

    def fake_basic_config(**kwargs):
        calls['kwargs'] = kwargs

    def _raise(_name):
        raise ImportError('missing')

    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)
    monkeypatch.setattr(logging_output.importlib, 'import_module', _raise)
    monkeypatch.setattr(logging, 'basicConfig', fake_basic_config)
    logging_output._configure_stdlib_logging('ERROR')
    assert calls['kwargs']['level'] == logging_output._level_to_int('ERROR')
    assert calls['kwargs']['format'] == '%(message)s'
    assert isinstance(calls['kwargs']['handlers'][0], logging_output._SafeStreamHandler)


def test_get_logger_structlog_failure(monkeypatch):
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)

    def _raise(*_args, **_kwargs):
        raise RuntimeError('boom')

    monkeypatch.setattr(logging_core, 'get_logger', _raise)
    logger = logging_output._get_logger('fallback')
    assert isinstance(logger, logging.Logger)
    assert logger.name == 'fallback'


def test_format_message_empty_suffix_fallback():
    class EmptyMapping(dict):
        def __bool__(self):
            return True

        def items(self):
            return iter(())

    assert logging_output._format_message('hello', EmptyMapping()) == 'hello'


def test_console_output_helpers_emit_lines():
    class StructLogger:
        def __init__(self):
            self.calls = []

        def info(self, message, **fields):
            self.calls.append((message, fields))

    logger = StructLogger()
    output = logging_output.ConsoleOutput.__new__(logging_output.ConsoleOutput)
    output._logger = logger
    output._json_output = False
    output._is_structlog = True

    output.blank()
    output.section('Title', width=3, char='-')
    output.kv('alpha', 1)
    output.items([('beta', 2)])
    output.payload({'gamma': 3, 'delta': 4}, keys=['gamma'])
    output.block('line1\nline2')

    messages = [item[0] for item in logger.calls]
    assert messages[0] == ''
    assert messages[1:4] == ['---', 'Title', '---']
    assert any(message == '{key}: {value}' for message in messages)
    assert any(message == 'line1' for message in messages)
    assert any(message == 'line2' for message in messages)


def test_output_module_reload_smoke(monkeypatch):
    module = importlib.reload(logging_output)

    monkeypatch.setattr(module, 'optional_available', lambda option, override=None: False)
    monkeypatch.setattr(logging, 'basicConfig', lambda **kwargs: None)

    module._CONFIGURED['value'] = False
    output = module.ConsoleOutput(json_output=False)

    output.log('', 'message')
    output.warning('warn')
    output.error('err')

    module._configure_output('info', json_output=False, pretty=False)
    module._configure_output('info', json_output=False, pretty=False)

    assert module._format_message('plain', {}) == 'plain'
    assert module._format_fields({}) == ''
    assert 'message' in module._format_json_message('message', 'info', {})
    assert module._get_logger('name').name == 'name'


def test_configure_output_structlog_exception_falls_back(monkeypatch):
    logging_output._CONFIGURED['value'] = False
    monkeypatch.setattr(logging_output, '_STRUCTLOG', SimpleNamespace(available=True))
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)

    def _raise(*_args, **_kwargs):
        raise RuntimeError('boom')

    called = {}

    def fake_configure_stdlib(level, stream=None):
        called['level'] = level
        called['stream'] = stream

    monkeypatch.setattr(logging_core, 'configure', _raise)
    monkeypatch.setattr(logging_output, '_configure_stdlib_logging', fake_configure_stdlib)
    logging_output._configure_output('info', json_output=False, pretty=False)
    assert called['level'] == 'INFO'


def test_configure_stdlib_logging_missing_rich_handler(monkeypatch):
    calls = {}

    def fake_basic_config(**kwargs):
        calls['kwargs'] = kwargs

    monkeypatch.setattr(logging, 'basicConfig', fake_basic_config)
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)
    monkeypatch.setattr(logging_output.importlib, 'import_module', lambda name: SimpleNamespace())
    logging_output._configure_stdlib_logging('WARNING')
    assert calls['kwargs']['level'] == logging_output._level_to_int('WARNING')
    assert isinstance(calls['kwargs']['handlers'][0], logging_output._SafeStreamHandler)


def test_safe_stream_handler_ignores_oserror(monkeypatch):
    class BadStream:
        def write(self, _message):
            raise OSError(22, 'Invalid argument')

        def flush(self):
            raise OSError(22, 'Invalid argument')

    handler = logging_output._SafeStreamHandler(BadStream())
    logger = logging.Logger('bad-stream')
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False

    def _raise(*_args, **_kwargs):
        raise AssertionError('handleError should not be called')

    monkeypatch.setattr(logging.Handler, 'handleError', _raise)
    logger.info('hello')


def test_format_message_format_exception_branch():
    message = logging_output._format_message('Hello {name', {'name': 'Ada'})
    assert message.endswith('name=Ada')
