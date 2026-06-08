"""Tests for logging output helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import logging
from collections.abc import Iterator
from collections.abc import Mapping
from typing import NoReturn

import pytest

import di_effect_stdlib.logging.core as logging_core
import di_effect_stdlib.logging.formatting as logging_formatting
import di_effect_stdlib.logging.output as logging_output
from tests._json import parse_json_mapping_text
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_resolve_json_output_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(logging_output._LOG_JSON_ENV, '1')
    assert logging_output._resolve_json_output(None) is True

    monkeypatch.setenv(logging_output._LOG_JSON_ENV, '0')
    assert logging_output._resolve_json_output(None) is False
    assert logging_output._resolve_json_output(True) is True
    assert logging_output._resolve_json_output(False) is False


def test_normalize_level_defaults() -> None:
    assert logging_output._normalize_level('') == logging_output._DEFAULT_LEVEL
    assert logging_output._normalize_level('warning') == 'WARNING'


def test_format_message_and_fields() -> None:
    assert logging_formatting.format_message('Hello {name}', {'name': 'Ada'}) == 'Hello Ada'
    fallback = logging_formatting.format_message('Hello {name', {'name': 'Ada'})
    assert fallback.endswith('name=Ada')


def test_format_json_message_payload() -> None:
    payload = parse_json_mapping_text(
        logging_formatting.format_json_message('hello', 'info', {'count': 2})
    )
    assert payload['level'] == 'info'
    assert payload['message'] == 'hello'
    assert payload['count'] == 2
    assert 'ts' in payload


def test_configure_stdlib_logging_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}

    def fake_basic_config(**kwargs: object) -> None:
        calls['kwargs'] = kwargs

    monkeypatch.setattr(logging, 'basicConfig', fake_basic_config)
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: False)
    logging_output._configure_stdlib_logging('INFO')
    assert calls['kwargs']['level'] == logging_output.level_to_int('INFO')
    assert calls['kwargs']['format'] == '%(message)s'
    assert isinstance(calls['kwargs']['handlers'][0], logging_output._SafeStreamHandler)


def test_configure_stdlib_logging_rich(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}

    class RichHandler:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

    def fake_basic_config(**kwargs: object) -> None:
        calls['kwargs'] = kwargs

    monkeypatch.setattr(logging, 'basicConfig', fake_basic_config)
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)
    monkeypatch.setattr(logging_output, '_is_rich_disabled', lambda: False)
    monkeypatch.setattr(logging_output, '_stream_is_tty', lambda stream: True)
    monkeypatch.setattr(
        logging_output.importlib,
        'import_module',
        lambda name: TestNamespace(RichHandler=RichHandler),
    )
    logging_output._configure_stdlib_logging('WARNING')
    assert calls['kwargs']['level'] == logging_output.level_to_int('WARNING')
    assert calls['kwargs']['handlers']


def test_configure_stdlib_logging_rich_disabled_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}

    def fake_basic_config(**kwargs: object) -> None:
        calls['kwargs'] = kwargs

    monkeypatch.setattr(logging, 'basicConfig', fake_basic_config)
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)
    monkeypatch.setattr(logging_output, '_is_rich_disabled', lambda: True)
    monkeypatch.setattr(logging_output, '_stream_is_tty', lambda stream: True)
    monkeypatch.setattr(
        logging_output.importlib,
        'import_module',
        lambda name: TestNamespace(RichHandler=object()),
    )
    logging_output._configure_stdlib_logging('WARNING')
    assert calls['kwargs']['level'] == logging_output.level_to_int('WARNING')
    assert isinstance(calls['kwargs']['handlers'][0], logging_output._SafeStreamHandler)


def test_configure_stdlib_logging_non_tty_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}

    def fake_basic_config(**kwargs: object) -> None:
        calls['kwargs'] = kwargs

    monkeypatch.setattr(logging, 'basicConfig', fake_basic_config)
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)
    monkeypatch.setattr(logging_output, '_is_rich_disabled', lambda: False)
    monkeypatch.setattr(logging_output, '_stream_is_tty', lambda stream: False)
    monkeypatch.setattr(
        logging_output.importlib,
        'import_module',
        lambda name: TestNamespace(RichHandler=object()),
    )
    logging_output._configure_stdlib_logging('WARNING')
    assert calls['kwargs']['level'] == logging_output.level_to_int('WARNING')
    assert isinstance(calls['kwargs']['handlers'][0], logging_output._SafeStreamHandler)


def test_configure_output_structlog_path(monkeypatch: pytest.MonkeyPatch) -> None:
    logging_output._CONFIGURED['value'] = False
    monkeypatch.setattr(logging_output, '_STRUCTLOG', TestNamespace(available=True))
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)
    called = {}

    def fake_configure(
        log_level: object, json_output: object, pretty: object, stream: object
    ) -> None:
        called['args'] = (log_level, json_output, pretty, stream)

    monkeypatch.setattr(logging_core, 'configure', fake_configure)
    logging_output._configure_output('error', json_output=True, pretty=False)
    assert called['args'][:3] == ('ERROR', True, False)
    assert logging_output._CONFIGURED['value'] is True


def test_configure_output_structlog_failure_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    logging_output._CONFIGURED['value'] = False
    monkeypatch.setattr(logging_output, '_STRUCTLOG', TestNamespace(available=True))
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)

    def _raise(*_args: object, **_kwargs: object) -> NoReturn:
        raise RuntimeError('boom')

    monkeypatch.setattr(logging_core, 'configure', _raise)

    called = {}

    def fake_configure_stdlib(level: object, stream: object = None) -> None:
        called['level'] = level
        called['stream'] = stream

    monkeypatch.setattr(logging_output, '_configure_stdlib_logging', fake_configure_stdlib)
    logging_output._configure_output('info', json_output=False, pretty=False)
    assert called['level'] == 'INFO'
    assert logging_output._CONFIGURED['value'] is True


def test_configure_output_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    logging_output._CONFIGURED['value'] = False
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: False)
    called = {}

    def fake_configure_stdlib(level: object, stream: object = None) -> None:
        called['level'] = level
        called['stream'] = stream

    monkeypatch.setattr(logging_output, '_configure_stdlib_logging', fake_configure_stdlib)
    logging_output._configure_output('info', json_output=False, pretty=False)
    assert called['level'] == 'INFO'


def test_console_output_init_sets_flags(monkeypatch: pytest.MonkeyPatch) -> None:
    logger = logging.getLogger('test-output')
    monkeypatch.setattr(logging_output, '_configure_output', lambda *args, **kwargs: None)
    monkeypatch.setattr(logging_output, '_get_logger', lambda name: logger)
    monkeypatch.setattr(logging_output, '_resolve_json_output', lambda value: True)

    output = logging_output.ConsoleOutput()
    assert output._json_output is True
    assert output._is_structlog is False


def test_console_output_log_structlog_fallback() -> None:
    class StructLogger:
        def __init__(self) -> None:
            self.calls = []

        def info(self, message: object, **fields: object) -> None:
            self.calls.append(('info', message, fields))

    logger = StructLogger()
    output = logging_output.ConsoleOutput.__new__(logging_output.ConsoleOutput)
    output._logger = logger
    output._json_output = False
    output._is_structlog = True

    output.log('warning', 'hello', count=1)
    assert logger.calls == [('info', 'hello', {'count': 1})]


def test_console_output_log_json_and_format() -> None:
    class CaptureLogger(logging.Logger):
        def __init__(self) -> None:
            super().__init__('capture')
            self.calls = []

        def log(self, level: object, msg: object, *args: object, **kwargs: object) -> None:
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


def test_configure_stdlib_logging_import_error(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}

    def fake_basic_config(**kwargs: object) -> None:
        calls['kwargs'] = kwargs

    def _raise(_name: object) -> NoReturn:
        raise ImportError('missing')

    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)
    monkeypatch.setattr(logging_output.importlib, 'import_module', _raise)
    monkeypatch.setattr(logging, 'basicConfig', fake_basic_config)
    logging_output._configure_stdlib_logging('ERROR')
    assert calls['kwargs']['level'] == logging_output.level_to_int('ERROR')
    assert calls['kwargs']['format'] == '%(message)s'
    assert isinstance(calls['kwargs']['handlers'][0], logging_output._SafeStreamHandler)


def test_get_logger_structlog_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)

    def _raise(*_args: object, **_kwargs: object) -> NoReturn:
        raise RuntimeError('boom')

    monkeypatch.setattr(logging_core, 'get_logger', _raise)
    logger = logging_output._get_logger('fallback')
    assert isinstance(logger, logging.Logger)
    assert logger.name == 'fallback'


def test_format_message_empty_suffix_fallback() -> None:
    class EmptyMapping(Mapping[str, object]):
        def __bool__(self) -> bool:
            return True

        def __getitem__(self, key: str) -> object:
            raise KeyError(key)

        def __iter__(self) -> Iterator[str]:
            return iter(())

        def __len__(self) -> int:
            return 1

    assert logging_formatting.format_message('hello', EmptyMapping()) == 'hello'


def test_console_output_helpers_emit_lines() -> None:
    class StructLogger:
        def __init__(self) -> None:
            self.calls = []

        def info(self, message: object, **fields: object) -> None:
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


def test_output_module_reload_smoke(monkeypatch: pytest.MonkeyPatch) -> None:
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

    assert logging_formatting.format_message('plain', {}) == 'plain'
    assert logging_formatting.format_fields({}) == ''
    assert 'message' in logging_formatting.format_json_message('message', 'info', {})
    assert module._get_logger('name').name == 'name'


def test_configure_output_structlog_exception_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    logging_output._CONFIGURED['value'] = False
    monkeypatch.setattr(logging_output, '_STRUCTLOG', TestNamespace(available=True))
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)

    def _raise(*_args: object, **_kwargs: object) -> NoReturn:
        raise RuntimeError('boom')

    called = {}

    def fake_configure_stdlib(level: object, stream: object = None) -> None:
        called['level'] = level
        called['stream'] = stream

    monkeypatch.setattr(logging_core, 'configure', _raise)
    monkeypatch.setattr(logging_output, '_configure_stdlib_logging', fake_configure_stdlib)
    logging_output._configure_output('info', json_output=False, pretty=False)
    assert called['level'] == 'INFO'


def test_configure_stdlib_logging_missing_rich_handler(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}

    def fake_basic_config(**kwargs: object) -> None:
        calls['kwargs'] = kwargs

    monkeypatch.setattr(logging, 'basicConfig', fake_basic_config)
    monkeypatch.setattr(logging_output, 'optional_available', lambda option, override=None: True)
    monkeypatch.setattr(logging_output.importlib, 'import_module', lambda name: TestNamespace())
    logging_output._configure_stdlib_logging('WARNING')
    assert calls['kwargs']['level'] == logging_output.level_to_int('WARNING')
    assert isinstance(calls['kwargs']['handlers'][0], logging_output._SafeStreamHandler)


def test_safe_stream_handler_ignores_oserror(monkeypatch: pytest.MonkeyPatch) -> None:
    class BadStream:
        def write(self, _message: object) -> NoReturn:
            raise OSError(22, 'Invalid argument')

        def flush(self) -> NoReturn:
            raise OSError(22, 'Invalid argument')

    handler = logging_output._SafeStreamHandler(BadStream())
    logger = logging.getLogger('bad-stream')
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False

    def _raise(*_args: object, **_kwargs: object) -> NoReturn:
        raise AssertionError('handleError should not be called')

    monkeypatch.setattr(logging.Handler, 'handleError', _raise)
    logger.info('hello')


def test_format_message_format_exception_branch() -> None:
    message = logging_formatting.format_message('Hello {name', {'name': 'Ada'})
    assert message.endswith('name=Ada')
