"""Tests for context and logging utilities."""

import builtins
import importlib
import io
import json
import sys
import types
from typing import Any

import pytest

import di_effect_stdlib.context as context_module
import di_effect_stdlib.logging as logging_module


def _require_structlog() -> None:
    if not logging_module._STRUCTLOG.available:
        pytest.skip('structlog is not installed')


def test_scoped_context_and_context_var():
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


def test_logging_pipeline_and_timer():
    _require_structlog()
    stream = io.StringIO()
    logging_module.configure(json_output=True, pretty=False, stream=stream)
    logger = logging_module.get_logger('demo', service='svc')
    logger.info('hello', value=1)

    line = stream.getvalue().strip().splitlines()[-1]
    payload = json.loads(line)
    assert payload['event'] == 'hello'
    assert payload['service'] == 'svc'
    assert 'node' in payload
    assert 'pid' in payload

    stream.seek(0)
    stream.truncate(0)
    with logging_module.Timer('work', logger):
        pass

    timer_line = stream.getvalue().strip().splitlines()[-1]
    timer_payload = json.loads(timer_line)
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
    assert json.loads(prod_line)['event'] == 'prod-log'

    logging_module.reset_defaults()
    pretty_stream = io.StringIO()
    logging_module.configure(json_output=True, pretty=True, stream=pretty_stream)
    logging_module.get_logger('pretty').info('pretty-log')
    pretty_payload = json.loads(pretty_stream.getvalue())
    assert pretty_payload['event'] == 'pretty-log'

    custom_stream = io.StringIO()
    logging_module.configure(
        log_level='unknown',
        json_output=True,
        pretty=True,
        stream=custom_stream,
        processors=[
            logging_module.add_logger_name,
            logging_module.safe_encode_event_dict,
            logging_module._STRUCTLOG.require('test_logging_pipeline_and_timer').processors.JSONRenderer(),
        ],
    )
    custom_logger = logging_module.get_logger('custom')
    custom_logger.info('custom-log')
    assert 'custom-log' in custom_stream.getvalue()


def test_logging_processors_and_decorator_paths():
    _require_structlog()
    event = {'_private': 'x', 'value': object()}
    encoded = logging_module.safe_encode_event_dict(None, None, event)
    assert encoded['_private'] == 'x'
    assert 'value' in encoded

    class DummyRecord:
        name = 'record-name'

    named = logging_module.add_logger_name(None, None, {'_record': DummyRecord()})
    assert named['logger'] == 'record-name'

    context_module.set_context_value('correlation_id', 'cid')
    enriched = logging_module.add_system_metadata(None, None, {})
    assert enriched['correlation_id'] == 'cid'

    logging_module.reset_defaults()
    log = logging_module.get_logger('auto')
    assert log is not None

    timer = logging_module.Timer('auto')
    timer.start().stop()

    @logging_module.Timer('decorator', log)
    def work():
        return 'ok'

    assert work() == 'ok'


def test_logging_typing_import_fallback(monkeypatch):
    _require_structlog()
    module_name = 'di_effect_stdlib.logging'
    original = sys.modules.get(module_name)
    if original is None:
        original = importlib.import_module(module_name)

    fake_typing = types.ModuleType('structlog.typing')
    fake_typing.FilteringBoundLogger = object
    fake_typing.Processor = object
    sys.modules['structlog.typing'] = fake_typing
    reloaded = importlib.reload(original)
    assert reloaded.FilteringBoundLogger is object

    sys.modules.pop('structlog.typing', None)
    real_import = builtins.__import__

    def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == 'structlog.typing':
            raise ImportError('simulated missing structlog.typing')
        return real_import(name, globals, locals, fromlist, level)

    with monkeypatch.context() as patch:
        patch.setattr(builtins, '__import__', fake_import)
        reloaded = importlib.reload(reloaded)
        assert reloaded.FilteringBoundLogger is Any
        assert 'typing.Callable' in str(reloaded.Processor)

    importlib.reload(reloaded)
