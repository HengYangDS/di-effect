"""Tests for di_effect_observability.plugins.logging."""

# ============================================================================
# Imports
# ============================================================================

import logging as stdlib_logging
from typing import NoReturn

import pytest

import di_effect_observability.plugins.logging as logging_module
from di_effect_core.events.envelope import build_event

# ============================================================================
# Fakes
# ============================================================================


class DummyLogger:
    def __init__(self) -> None:
        self.calls = []

    def info(self, event: object, **kwargs: object) -> None:
        self.calls.append(('info', event, kwargs))

    def error(self, event: object, **kwargs: object) -> None:
        self.calls.append(('error', event, kwargs))


# ============================================================================
# Tests
# ============================================================================


def test_get_logger_prefers_stdlib(monkeypatch: pytest.MonkeyPatch) -> None:
    sentinel = object()

    class StubStdlib:
        available = True

        @staticmethod
        def get_logger(_name: object) -> object:
            return sentinel

        def require(self, _feature: object) -> object:
            return self

    class StubStructlog:
        available = True

        @staticmethod
        def get_logger(_name: object) -> object:
            return object()

        def require(self, _feature: object) -> object:
            return self

    stub_stdlib = StubStdlib()
    stub_struct = StubStructlog()
    monkeypatch.setattr(logging_module, '_STDLIB_LOGGING', stub_stdlib)
    monkeypatch.setattr(logging_module, '_STRUCTLOG', stub_struct)
    assert logging_module.get_logger('demo') is sentinel


def test_get_logger_skips_stdlib_without_structlog(monkeypatch: pytest.MonkeyPatch) -> None:
    class StubStdlib:
        available = True

        @staticmethod
        def get_logger(_name: object) -> object:
            return object()

        def require(self, _feature: object) -> object:
            return self

    class StubStructlog:
        available = False

    stub_stdlib = StubStdlib()
    stub_struct = StubStructlog()
    monkeypatch.setattr(logging_module, '_STDLIB_LOGGING', stub_stdlib)
    monkeypatch.setattr(logging_module, '_STRUCTLOG', stub_struct)
    logger = logging_module.get_logger('demo')
    assert isinstance(logger, stdlib_logging.Logger)
    assert logger.name == 'demo'


def test_get_logger_falls_back_to_structlog(monkeypatch: pytest.MonkeyPatch) -> None:
    sentinel = object()

    class StubStdlib:
        available = False

    class StubStructlog:
        available = True

        @staticmethod
        def get_logger(_name: object) -> object:
            return sentinel

        def require(self, _feature: object) -> object:
            return self

    stub_stdlib = StubStdlib()
    stub_struct = StubStructlog()
    monkeypatch.setattr(logging_module, '_STDLIB_LOGGING', stub_stdlib)
    monkeypatch.setattr(logging_module, '_STRUCTLOG', stub_struct)
    assert logging_module.get_logger('demo') is sentinel


def test_get_logger_handles_stdlib_error(monkeypatch: pytest.MonkeyPatch) -> None:
    sentinel = object()

    class StubStdlib:
        available = True

        def require(self, _feature: object) -> NoReturn:
            raise RuntimeError('boom')

    class StubStructlog:
        available = True

        @staticmethod
        def get_logger(_name: object) -> object:
            return sentinel

        def require(self, _feature: object) -> object:
            return self

    monkeypatch.setattr(logging_module, '_STDLIB_LOGGING', StubStdlib())
    monkeypatch.setattr(logging_module, '_STRUCTLOG', StubStructlog())
    assert logging_module.get_logger('demo') is sentinel


def test_get_logger_falls_back_to_stdlib(monkeypatch: pytest.MonkeyPatch) -> None:
    class StubStdlib:
        available = False

    class StubStructlog:
        available = False

    stub_stdlib = StubStdlib()
    stub_struct = StubStructlog()
    monkeypatch.setattr(logging_module, '_STDLIB_LOGGING', stub_stdlib)
    monkeypatch.setattr(logging_module, '_STRUCTLOG', stub_struct)
    logger = logging_module.get_logger('demo')
    assert isinstance(logger, stdlib_logging.Logger)
    assert logger.name == 'demo'


def test_structured_logging_plugin_emits_calls() -> None:
    logger = DummyLogger()
    plugin = logging_module.StructuredLoggingPlugin(logger=logger, enabled=True)
    context = {'path': ['demo.dep'], 'backend.map': {'selected': 'immutables'}}

    plugin.on_event(
        build_event(
            'di.resolve.start',
            payload={'dependency': 'demo.dep', 'scope': 'request'},
            context=context,
        )
    )
    plugin.on_event(
        build_event(
            'di.resolve.end',
            payload={'dependency': 'demo.dep', 'scope': 'request', 'duration_ms': 1.2},
            context=context,
        )
    )
    plugin.on_event(
        build_event(
            'di.resolve.error',
            payload={'dependency': 'demo.dep', 'scope': 'request', 'error': 'boom'},
            context=context,
        )
    )
    plugin.on_event(
        build_event('di.computation.start', payload={'computation': 'work'}, context={})
    )
    plugin.on_event(
        build_event(
            'di.computation.end', payload={'computation': 'work', 'duration_ms': 2.4}, context={}
        )
    )
    plugin.on_event(
        build_event('di.scope.enter', payload={'scope': 'request', 'bindings': ['a']}, context={})
    )
    plugin.on_event(
        build_event(
            'di.scope.exit', payload={'scope': 'request', 'stats': {'duration_ms': 1.0}}, context={}
        )
    )

    events = [call[1] for call in logger.calls]
    assert 'di.resolve.start' in events
    assert 'di.resolve.end' in events
    assert 'di.resolve.error' in events
    assert 'di.computation.start' in events
    assert 'di.computation.end' in events
    assert 'di.scope.enter' in events
    assert 'di.scope.exit' in events


def test_structured_logging_plugin_falls_back_to_info() -> None:
    calls = []

    class MinimalLogger:
        def info(self, event: object, **kwargs: object) -> None:
            calls.append((event, kwargs))

    plugin = logging_module.StructuredLoggingPlugin(logger=MinimalLogger(), enabled=True)
    plugin.on_event(
        build_event(
            'di.resolve.start',
            severity='notice',
            payload={'dependency': 'demo', 'scope': 'request'},
            context={},
        )
    )
    assert calls


def test_structured_logging_plugin_disabled() -> None:
    logger = DummyLogger()
    plugin = logging_module.StructuredLoggingPlugin(logger=logger, enabled=False)
    plugin.on_event(
        build_event(
            'di.resolve.start', payload={'dependency': 'demo', 'scope': 'scope'}, context={}
        )
    )
    plugin.on_event(
        build_event(
            'di.resolve.end',
            payload={'dependency': 'demo', 'scope': 'scope', 'duration_ms': 1.0},
            context={},
        )
    )
    plugin.on_event(
        build_event(
            'di.resolve.error',
            payload={'dependency': 'demo', 'scope': 'scope', 'error': 'boom'},
            context={},
        )
    )
    plugin.on_event(
        build_event('di.computation.start', payload={'computation': 'work'}, context={})
    )
    plugin.on_event(
        build_event(
            'di.computation.end', payload={'computation': 'work', 'duration_ms': 1.0}, context={}
        )
    )
    plugin.on_event(
        build_event('di.scope.enter', payload={'scope': 'scope', 'bindings': ['a']}, context={})
    )
    plugin.on_event(
        build_event(
            'di.scope.exit', payload={'scope': 'scope', 'stats': {'duration_ms': 1.0}}, context={}
        )
    )
    assert logger.calls == []


def test_structured_logging_plugin_safe_encodes_payload() -> None:
    class Weird:
        def __repr__(self) -> str:
            return '<Weird>'

    logger = DummyLogger()
    plugin = logging_module.StructuredLoggingPlugin(logger=logger, enabled=True)
    plugin.on_event(
        build_event('di.resolve.start', payload={'obj': Weird()}, context={'tags': {'a'}})
    )

    _level, _event, payload = logger.calls[0]
    assert payload['obj'] == '<Weird>'
    assert payload['context']['tags'] == ['a']
