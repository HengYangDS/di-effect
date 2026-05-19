"""Tests for context and logging utilities."""

# ============================================================================
# Imports
# ============================================================================

import builtins
import importlib
import io
import json
import sys

import pytest

import di_effect_stdlib.logging.core as logging_module
import di_effect_stdlib.logging.runtime.processors as logging_processors
import di_effect_stdlib.logging.runtime.timer as logging_timer
import di_effect_stdlib.runtime.context as context_module
from tests._json import parse_json_mapping_text
from tests._json import render_json_document_text
from tests._namespace import TestNamespace
from tests._namespace import module_double

# ============================================================================
# Private Helpers
# ============================================================================


class _StubOptional:
    def __init__(self, module: object) -> None:
        self._module = module
        self.available = True

    def require(self, _feature: object = '') -> object:
        return self._module


class _StubStructlogLogger:
    def __init__(self, name: object, processors: object, stream: object) -> None:
        self._name = name
        self._processors = list(processors or [])
        self._stream = stream
        self._context = {}

    def bind(self, **kwargs: object) -> object:
        self._context.update(kwargs)
        return self

    def info(self, event: object, **kwargs: object) -> None:
        event_dict = dict(self._context)
        event_dict.update(kwargs)
        event_dict['event'] = event
        payload = event_dict
        for processor in self._processors:
            payload = processor(self, 'info', payload)
        if isinstance(payload, str):
            self._stream.write(payload + '\n')
        else:
            self._stream.write(render_json_document_text(payload, indent=None))


class _StubStructlogModule:
    def __init__(self) -> None:
        self._processors = []
        self._stream = sys.stdout
        self.contextvars = TestNamespace(merge_contextvars=self._merge_contextvars)
        self.processors = TestNamespace(
            add_log_level=self._add_log_level,
            TimeStamper=self._TimeStamper,
            StackInfoRenderer=self._StackInfoRenderer,
            format_exc_info=self._format_exc_info,
            JSONRenderer=self._JSONRenderer,
        )
        self.dev = TestNamespace(ConsoleRenderer=self._ConsoleRenderer)

    def _merge_contextvars(self, _logger: object, _method: object, event_dict: object) -> object:
        return event_dict

    def _add_log_level(self, _logger: object, method_name: object, event_dict: object) -> object:
        """Return add log level."""
        event_dict['level'] = method_name
        return event_dict

    class _TimeStamper:
        def __init__(self, fmt: object = 'iso', utc: object = True) -> None:
            _ = fmt
            self._utc = utc

        def __call__(self, _logger: object, _method: object, event_dict: object) -> object:
            event_dict['timestamp'] = '1970-01-01T00:00:00Z' if self._utc else '1970-01-01T00:00:00'
            return event_dict

    class _StackInfoRenderer:
        def __call__(self, _logger: object, _method: object, event_dict: object) -> object:
            return event_dict

    def _format_exc_info(self, _logger: object, _method: object, event_dict: object) -> object:
        return event_dict

    class _JSONRenderer:
        def __init__(self, serializer: object = None) -> None:
            self._serializer = serializer or json.dumps

        def __call__(self, _logger: object, _method: object, event_dict: object) -> object:
            return self._serializer(event_dict)

    class _ConsoleRenderer:
        def __init__(self, colors: object = True) -> None:
            _ = colors

        def __call__(self, _logger: object, _method: object, event_dict: object) -> object:
            return str(event_dict.get('event', ''))

    class PrintLoggerFactory:
        def __init__(self, file: object) -> None:
            self.file = file

    def make_filtering_bound_logger(self, _level: object) -> object:
        return _StubStructlogLogger

    def configure(
        self,
        *,
        processors: object,
        wrapper_class: object,
        context_class: object,
        logger_factory: object,
        cache_logger_on_first_use: object = True,
        **_kwargs: object,
    ) -> None:
        _ = wrapper_class
        _ = context_class
        _ = cache_logger_on_first_use
        self._processors = list(processors or [])
        self._stream = getattr(logger_factory, 'file', sys.stdout)

    def get_logger(self, name: object = None) -> object:
        return _StubStructlogLogger(name, self._processors, self._stream)

    def reset_defaults(self) -> None:
        self._processors = []
        self._stream = sys.stdout


def _install_structlog_stub() -> None:
    """Return install structlog stub."""
    if logging_module._STRUCTLOG.available:
        return
    stub = _StubStructlogModule()
    logging_module._STRUCTLOG = _StubOptional(stub)
    sys.modules['structlog'] = stub
    sys.modules['structlog.processors'] = stub.processors
    sys.modules['structlog.contextvars'] = stub.contextvars
    sys.modules['structlog.dev'] = stub.dev


# ============================================================================
# Tests
# ============================================================================


def test_scoped_context_and_context_var() -> None:
    assert context_module.get_context_value('missing') is None

    context_module.set_context_value('alpha', 1)
    assert context_module.get_context_value('alpha') == 1

    with context_module.scoped_context(alpha=2, beta='x'):
        assert context_module.get_context_value('alpha') == 2
        assert context_module.get_context_value('beta') == 'x'

    assert context_module.get_context_value('alpha') == 1

    var = context_module.ScopedContextVar('counter', default=0)
    assert var.get() == 0
    with var.set(5):
        assert var.get() == 5
    assert var.get() == 0


def test_logging_pipeline_and_timer() -> None:
    _require_structlog()
    stream = io.StringIO()
    logging_module.configure(json_output=True, pretty=False, stream=stream)
    logger = logging_module.get_logger('demo', service='svc')
    logger.info('hello', value=1)

    line = stream.getvalue().strip().splitlines()[-1]
    payload = parse_json_mapping_text(line)
    assert payload['event'] == 'hello'
    assert payload['service'] == 'svc'
    assert 'node' in payload
    assert 'pid' in payload

    stream.seek(0)
    stream.truncate(0)
    with logging_timer.Timer('work', logger):
        pass

    timer_line = stream.getvalue().strip().splitlines()[-1]
    timer_payload = parse_json_mapping_text(timer_line)
    assert timer_payload['event'].startswith('Timer:')

    logging_module.reset_defaults()

    dev_stream = io.StringIO()
    logging_module.configure_development(stream=dev_stream, safe_encode_values=False)
    dev_logger = logging_module.get_logger('dev')
    dev_logger.info('dev-log')
    assert 'dev-log' in dev_stream.getvalue()

    prod_stream = io.StringIO()
    logging_module.configure_production(stream=prod_stream)
    prod_logger = logging_module.get_logger('prod')
    prod_logger.info('prod-log')
    prod_line = prod_stream.getvalue().strip().splitlines()[-1]
    assert parse_json_mapping_text(prod_line)['event'] == 'prod-log'

    logging_module.reset_defaults()
    pretty_stream = io.StringIO()
    logging_module.configure(json_output=True, pretty=True, stream=pretty_stream)
    logging_module.get_logger('pretty').info('pretty-log')
    pretty_payload = parse_json_mapping_text(pretty_stream.getvalue())
    assert pretty_payload['event'] == 'pretty-log'

    custom_stream = io.StringIO()
    logging_module.configure(
        log_level='unknown',
        json_output=True,
        pretty=True,
        stream=custom_stream,
        processors=[
            logging_processors.add_logger_name,
            logging_processors.safe_encode_event_dict,
            logging_module._STRUCTLOG.require(
                'test_logging_pipeline_and_timer'
            ).processors.JSONRenderer(),
        ],
    )
    custom_logger = logging_module.get_logger('custom')
    custom_logger.info('custom-log')
    assert 'custom-log' in custom_stream.getvalue()


def test_logging_processors_and_decorator_paths() -> None:
    _require_structlog()
    event = {'_private': 'x', 'value': object()}
    encoded = logging_processors.safe_encode_event_dict(None, None, event)
    assert encoded['_private'] == 'x'
    assert 'value' in encoded

    class DummyRecord:
        name = 'record-name'

    named = logging_processors.add_logger_name(None, None, {'_record': DummyRecord()})
    assert named['logger'] == 'record-name'

    context_module.set_context_value('correlation_id', 'cid')
    enriched = logging_processors.add_system_metadata(None, None, {})
    assert enriched['correlation_id'] == 'cid'

    logging_module.reset_defaults()
    log = logging_module.get_logger('auto')
    assert log is not None

    timer = logging_timer.Timer('auto')
    timer.start().stop()

    @logging_timer.Timer('decorator', log)
    def work() -> str:
        return 'ok'

    assert work() == 'ok'


def test_logging_auto_configure_defaults() -> None:
    _require_structlog()
    logging_module.reset_defaults()
    logging_module.configure_defaults(log_level='WARNING', auto_configure=False)
    with pytest.raises(RuntimeError, match='Logging not configured'):
        logging_module.get_logger('missing')
    logging_module.set_auto_configure(True)
    logger = logging_module.get_logger('ready')
    assert logger is not None
    logging_module.reset_defaults()


def test_logging_typing_import_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    _require_structlog()
    module_name = 'di_effect_stdlib.logging.core'
    original = sys.modules.get(module_name)
    if original is None:
        original = importlib.import_module(module_name)

    fake_typing = module_double('structlog.typing')
    fake_typing.FilteringBoundLogger = object
    fake_typing.Processor = object
    sys.modules['structlog.typing'] = fake_typing
    reloaded = importlib.reload(original)
    assert reloaded.FilteringBoundLogger is object

    sys.modules.pop('structlog.typing', None)
    real_import = builtins.__import__

    def fake_import(
        name: object,
        globals: object = None,
        locals: object = None,
        fromlist: object = (),
        level: object = 0,
    ) -> object:
        if name == 'structlog.typing':
            raise ImportError('simulated missing structlog.typing')
        return real_import(name, globals, locals, fromlist, level)

    with monkeypatch.context() as patch:
        patch.setattr(builtins, '__import__', fake_import)
        reloaded = importlib.reload(reloaded)
        assert reloaded.FilteringBoundLogger is object
        assert 'collections.abc.Callable' in str(reloaded.Processor)

    importlib.reload(reloaded)


# ============================================================================
# Module State
# ============================================================================

_require_structlog = _install_structlog_stub
