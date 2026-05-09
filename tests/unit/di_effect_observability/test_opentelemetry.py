"""Tests for OpenTelemetry plugin integration."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

import pytest

import di_effect_observability.plugins.opentelemetry as otel_module
from di_effect_core.events.envelope import build_event

# ============================================================================
# Fakes
# ============================================================================


class DummyStatusCode:
    OK = 'ok'
    ERROR = 'error'


class DummyStatus:
    def __init__(self, code: object, description: object = None) -> None:
        self.code = code
        self.description = description


class DummySpan:
    def __init__(self, name: object, attributes: object = None) -> None:
        self.name = name
        self.attributes = dict(attributes or {})
        self.status = None
        self.events = []
        self.exceptions = []
        self.ended = False

    def set_status(self, status: object) -> None:
        self.status = status

    def set_attribute(self, key: object, value: object) -> None:
        self.attributes[key] = value

    def add_event(self, name: object, attributes: object = None) -> None:
        self.events.append((name, dict(attributes or {})))

    def record_exception(self, exc: object) -> None:
        self.exceptions.append(exc)

    def end(self) -> None:
        self.ended = True


class DummyCounter:
    def __init__(self, name: object) -> None:
        self.name = name
        self.calls = []

    def add(self, value: object, attributes: object = None) -> None:
        self.calls.append((value, dict(attributes or {})))


class DummyHistogram:
    def __init__(self, name: object) -> None:
        self.name = name
        self.calls = []

    def record(self, value: object, attributes: object = None) -> None:
        self.calls.append((value, dict(attributes or {})))


class DummyMeter:
    def __init__(self) -> None:
        self.counters = {}
        self.histograms = {}

    def create_counter(self, name: object) -> object:
        counter = DummyCounter(name)
        self.counters[name] = counter
        return counter

    def create_histogram(self, name: object, unit: object = None) -> object:
        histogram = DummyHistogram(name)
        self.histograms[name] = histogram
        return histogram


class DummyTracer:
    def __init__(self) -> None:
        self.spans = []

    def start_span(self, name: object, attributes: object = None) -> object:
        span = DummySpan(name, attributes=attributes)
        self.spans.append(span)
        return span


class DummyMetrics:
    def __init__(self) -> None:
        self.meter = DummyMeter()

    def get_meter(self, _name: object) -> object:
        return self.meter


class DummyTrace:
    def __init__(self) -> None:
        self.tracer = DummyTracer()

    def get_tracer(self, _name: object) -> object:
        return self.tracer


# ============================================================================
# Private Helpers
# ============================================================================


def _patch_otel(monkeypatch: pytest.MonkeyPatch) -> object:
    """Return patch otel."""
    dummy_metrics = DummyMetrics()
    dummy_trace = DummyTrace()
    monkeypatch.setattr(
        otel_module,
        '_load_otel',
        lambda: (dummy_metrics, dummy_trace, DummyStatus, DummyStatusCode),
    )
    return dummy_metrics, dummy_trace


# ============================================================================
# Tests
# ============================================================================


def test_load_otel_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    stub = type('Stub', (), {'available': False})()
    monkeypatch.setattr(otel_module, '_OTEL', stub)
    monkeypatch.setattr(otel_module, '_OTEL_SDK', stub)
    monkeypatch.setattr(otel_module, '_OTEL_STATE', None)
    metrics, trace, status, status_code = otel_module._load_otel()
    assert metrics is None
    assert trace is None
    assert status is None
    assert status_code is None


def test_load_otel_attribute_error(monkeypatch: pytest.MonkeyPatch) -> None:
    class Stub:
        available = True

        def require(self, _feature: object) -> object:
            return self

    stub = Stub()
    monkeypatch.setattr(otel_module, '_OTEL', stub)
    monkeypatch.setattr(otel_module, '_OTEL_SDK', stub)
    monkeypatch.setattr(otel_module, '_OTEL_STATE', None)
    metrics, trace, status, status_code = otel_module._load_otel()
    assert metrics is None
    assert trace is None
    assert status is None
    assert status_code is None


def test_load_otel_success(monkeypatch: pytest.MonkeyPatch) -> None:
    class StubTrace:
        Status = DummyStatus
        StatusCode = DummyStatusCode

    class StubOtel:
        def __init__(self) -> None:
            self.available = True
            self.metrics = object()
            self.trace = StubTrace()

        def require(self, _feature: object) -> object:
            return self

    class StubSdk:
        available = True

        def require(self, _feature: object) -> object:
            return self

    stub = StubOtel()
    monkeypatch.setattr(otel_module, '_OTEL', stub)
    monkeypatch.setattr(otel_module, '_OTEL_SDK', StubSdk())
    monkeypatch.setattr(otel_module, '_OTEL_STATE', None)
    metrics, trace, status, status_code = otel_module._load_otel()
    assert metrics is stub.metrics
    assert trace is stub.trace
    assert status is StubTrace.Status
    assert status_code is StubTrace.StatusCode


def test_load_otel_uses_cached_state(monkeypatch: pytest.MonkeyPatch) -> None:
    cached = (object(), object(), object(), object())
    monkeypatch.setattr(otel_module, '_OTEL_STATE', cached)
    assert otel_module._load_otel() is cached


def test_backend_label() -> None:
    assert otel_module._backend_label({}) == 'unknown'
    assert otel_module._backend_label({'backend.map': {'selected': 'immutables'}}) == 'immutables'


def test_context_attributes_includes_ids() -> None:
    attrs = otel_module._context_attributes(
        {
            'correlation_id': 'corr',
            'run_id': 'run',
            'scope_id': 'scope',
            'trace_id': 'trace',
            'span_id': 'span',
        }
    )
    assert attrs['di.correlation_id'] == 'corr'
    assert attrs['di.run_id'] == 'run'
    assert attrs['di.scope_id'] == 'scope'
    assert attrs['di.trace_id'] == 'trace'
    assert attrs['di.span_id'] == 'span'


def test_otel_plugin_dependency_flow(monkeypatch: pytest.MonkeyPatch) -> None:
    metrics, _trace = _patch_otel(monkeypatch)
    plugin = otel_module.OpenTelemetryPlugin(slow_threshold_ms=1.0, enabled=True)
    context = {
        'registry_version': 1,
        'graph_version': 2,
        'backend.map': {'selected': 'immutables'},
    }
    plugin.on_event(
        build_event(
            'di.resolve.start',
            payload={'dependency': 'demo', 'scope': 'request'},
            context=context,
        )
    )
    span = context.get('_otel_span')
    assert span is not None
    assert span.attributes['di.dependency'] == 'demo'

    plugin.on_event(
        build_event(
            'di.resolve.end',
            payload={'dependency': 'demo', 'scope': 'request', 'duration_ms': 5.0},
            context=context,
        )
    )
    assert span.ended is True
    counter = metrics.meter.counters['di.resolve.count']
    histogram = metrics.meter.histograms['di.resolve.duration']
    assert counter.calls[0][1]['di.dependency'] == 'demo'
    assert histogram.calls[0][0] == 5.0
    assert span.events


def test_otel_plugin_error_flow(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_otel(monkeypatch)
    plugin = otel_module.OpenTelemetryPlugin(enabled=True)
    context = {}
    plugin.on_event(
        build_event(
            'di.resolve.start', payload={'dependency': 'demo', 'scope': 'request'}, context=context
        )
    )
    span = context.get('_otel_span')
    plugin.on_event(
        build_event(
            'di.resolve.error',
            payload={'dependency': 'demo', 'scope': 'request', 'error': 'boom'},
            context=context,
        )
    )
    assert span.ended is True
    assert span.exceptions


def test_otel_plugin_error_flow_with_error_code(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_otel(monkeypatch)
    plugin = otel_module.OpenTelemetryPlugin(enabled=True)
    context = {}
    plugin.on_event(
        build_event(
            'di.resolve.start', payload={'dependency': 'demo', 'scope': 'request'}, context=context
        )
    )
    span = context.get('_otel_span')
    plugin.on_event(
        build_event(
            'di.resolve.error',
            payload={'dependency': 'demo', 'scope': 'request', 'error': 'boom', 'error_code': 'E1'},
            context=context,
        )
    )
    assert span.attributes['di.error_code'] == 'E1'


def test_otel_plugin_error_flow_missing_label(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_otel(monkeypatch)
    plugin = otel_module.OpenTelemetryPlugin(enabled=True)
    plugin.resolve_error_counter = DummyCounter('di.resolve.error')
    context = {'_otel_span': DummySpan('span')}
    plugin._handle_resolve_error(
        build_event('di.resolve.error', payload={'error': 'boom'}, context=context)
    )
    assert plugin.resolve_error_counter.calls == []


def test_otel_plugin_scope_flow(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_otel(monkeypatch)
    plugin = otel_module.OpenTelemetryPlugin(enabled=True)
    plugin.on_event(
        build_event(
            'di.scope.enter',
            payload={'scope': 'request', 'bindings': ['a']},
            context={'backend.map': {'selected': 'immutables'}},
        )
    )
    plugin.on_event(
        build_event(
            'di.scope.exit',
            payload={
                'scope': 'request',
                'stats': {'duration_ms': 2.0, 'instances_created': 1, 'bindings_count': 1},
            },
            context={},
        )
    )


def test_otel_plugin_scope_exit_without_enter(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_otel(monkeypatch)
    plugin = otel_module.OpenTelemetryPlugin(enabled=True)
    plugin.on_event(
        build_event(
            'di.scope.exit', payload={'scope': 'request', 'stats': {'duration_ms': 1.0}}, context={}
        )
    )


def test_otel_plugin_computation_flow(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_otel(monkeypatch)
    plugin = otel_module.OpenTelemetryPlugin(enabled=True)
    context = {}
    plugin.on_event(
        build_event('di.computation.start', payload={'computation': 'work'}, context=context)
    )
    plugin.on_event(
        build_event(
            'di.computation.end',
            payload={'computation': 'work', 'duration_ms': 2.0},
            context=context,
        )
    )


def test_otel_plugin_missing_spans(monkeypatch: pytest.MonkeyPatch) -> None:
    _metrics, _trace = _patch_otel(monkeypatch)
    plugin = otel_module.OpenTelemetryPlugin(slow_threshold_ms=10.0, enabled=True)
    plugin.on_event(
        build_event(
            'di.resolve.end', payload={'dependency': 'demo', 'duration_ms': 1.0}, context={}
        )
    )
    plugin.on_event(
        build_event(
            'di.resolve.end', payload={'dependency': 'demo', 'duration_ms': 20.0}, context={}
        )
    )
    plugin.on_event(
        build_event('di.resolve.error', payload={'dependency': 'demo', 'error': 'boom'}, context={})
    )
    plugin.on_event(
        build_event(
            'di.computation.end', payload={'computation': 'work', 'duration_ms': 1.0}, context={}
        )
    )
    otel_module._scope_span_stack.set((None,))
    plugin.on_event(
        build_event(
            'di.scope.exit', payload={'scope': 'scope', 'stats': {'duration_ms': 1.0}}, context={}
        )
    )
    otel_module._scope_span_stack.set(())


def test_otel_plugin_resolve_end_missing_label_or_duration(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_otel(monkeypatch)
    plugin = otel_module.OpenTelemetryPlugin(enabled=True)
    plugin.on_event(
        build_event('di.resolve.end', payload={'dependency': '', 'duration_ms': 1.0}, context={})
    )
    plugin.on_event(build_event('di.resolve.end', payload={'dependency': 'demo'}, context={}))


def test_otel_handlers_skip_without_required_state() -> None:
    plugin = otel_module.OpenTelemetryPlugin(enabled=False)
    plugin.enabled = True

    plugin.tracer = None
    plugin._handle_resolve_start(
        build_event(
            'di.resolve.start', payload={'dependency': 'demo', 'scope': 'request'}, context={}
        )
    )

    plugin._status_cls = None
    plugin._status_code_cls = None
    plugin._handle_resolve_end(
        build_event(
            'di.resolve.end',
            payload={'dependency': 'demo', 'duration_ms': 1.0},
            context={},
        )
    )

    plugin._status_cls = DummyStatus
    plugin._status_code_cls = DummyStatusCode
    plugin.resolve_counter = None
    plugin.resolve_duration = None
    plugin.slow_resolve_counter = None
    plugin._handle_resolve_end(
        build_event(
            'di.resolve.end',
            payload={'dependency': 'demo', 'duration_ms': 1.0},
            context={},
        )
    )

    plugin._status_cls = None
    plugin._status_code_cls = None
    plugin.resolve_error_counter = None
    plugin._handle_resolve_error(
        build_event('di.resolve.error', payload={'dependency': 'demo', 'error': 'boom'}, context={})
    )

    plugin.tracer = None
    plugin._handle_computation_start(
        build_event('di.computation.start', payload={'computation': 'work'}, context={})
    )

    plugin._status_cls = None
    plugin._status_code_cls = None
    plugin._handle_computation_end(
        build_event(
            'di.computation.end',
            payload={'computation': 'work', 'duration_ms': 1.0},
            context={},
        )
    )

    plugin.tracer = None
    plugin._handle_scope_enter(
        build_event('di.scope.enter', payload={'scope': 'scope', 'bindings': []}, context={})
    )

    plugin._status_cls = None
    plugin._status_code_cls = None
    plugin._handle_scope_exit(
        build_event('di.scope.exit', payload={'scope': 'scope', 'stats': {}}, context={})
    )


def test_otel_plugin_ignores_unknown_event(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_otel(monkeypatch)
    plugin = otel_module.OpenTelemetryPlugin(enabled=True)
    plugin.on_event(build_event('di.unknown.event', payload={}, context={}))


def test_otel_plugin_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(otel_module, '_load_otel', lambda: (None, None, None, None))
    plugin = otel_module.OpenTelemetryPlugin(enabled=True)
    assert plugin.tracer is None
    plugin.on_event(
        build_event(
            'di.resolve.start', payload={'dependency': 'demo', 'scope': 'scope'}, context={}
        )
    )
    plugin.on_event(
        build_event(
            'di.resolve.end', payload={'dependency': 'demo', 'duration_ms': 1.0}, context={}
        )
    )
    plugin.on_event(
        build_event('di.resolve.error', payload={'dependency': 'demo', 'error': 'boom'}, context={})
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


def test_otel_plugin_disabled_skips_loading(monkeypatch: pytest.MonkeyPatch) -> None:
    def _boom() -> NoReturn:
        raise AssertionError('load should not be called when disabled')

    monkeypatch.setattr(otel_module, '_load_otel', _boom)
    plugin = otel_module.OpenTelemetryPlugin(enabled=False)
    assert plugin.enabled is False
    assert plugin.tracer is None
