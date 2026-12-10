"""Tests for the OpenTelemetry plugin, on the real SDK's in-memory exporter and reader."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import NoReturn

import pytest
from opentelemetry import trace
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode

import di_effect_observability.plugins.opentelemetry as otel_module
from di_effect_core.events.context import event_context
from di_effect_core.events.envelope import build_event
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.scopes import scope_context_base
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope

# ============================================================================
# Fixtures
# ============================================================================


class Telemetry:
    """A plugin whose tracer and meter write to in-memory stores."""

    def __init__(self, plugin: otel_module.OpenTelemetryPlugin) -> None:
        self.plugin = plugin
        self.spans = InMemorySpanExporter()
        self.reader = InMemoryMetricReader()
        tracer_provider = TracerProvider()
        tracer_provider.add_span_processor(SimpleSpanProcessor(self.spans))
        meter = MeterProvider(metric_readers=[self.reader]).get_meter("test")
        plugin.tracer = tracer_provider.get_tracer("test")
        plugin.resolve_counter = meter.create_counter("di.resolve.count")
        plugin.resolve_duration = meter.create_histogram("di.resolve.duration", unit="ms")
        plugin.slow_resolve_counter = meter.create_counter("di.resolve.slow")
        plugin.resolve_error_counter = meter.create_counter("di.resolve.error")

    def emit(self, name: str, context: dict[str, object], **payload: object) -> None:
        self.plugin.on_event(build_event(name, payload=payload, context=context))

    def span(self, name: str) -> ReadableSpan:
        (span,) = [span for span in self.spans.get_finished_spans() if span.name == name]
        return span

    def counts(self) -> dict[str, float]:
        data = self.reader.get_metrics_data()
        counts: dict[str, float] = {}
        for resource in data.resource_metrics if data else ():
            for scope in resource.scope_metrics:
                for metric in scope.metrics:
                    counts[metric.name] = sum(
                        getattr(point, "value", getattr(point, "count", 0))
                        for point in metric.data.data_points
                    )
        return counts


@pytest.fixture
def telemetry() -> Iterator[Telemetry]:
    plugin = otel_module.OpenTelemetryPlugin(slow_threshold_ms=5.0)
    assert plugin.enabled
    yield Telemetry(plugin)
    assert trace.get_current_span() is trace.INVALID_SPAN


# ============================================================================
# Tests: loading
# ============================================================================


def test_the_plugin_turns_on_once_the_sdk_is_installed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(otel_module, "_OTEL_STATE", None)

    state = otel_module._load_otel()

    assert state is not None
    assert state.trace is importlib.import_module("opentelemetry.trace")
    assert state.status_code is StatusCode
    assert otel_module._load_otel() is state


def test_a_failed_import_is_not_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(otel_module, "_OTEL_STATE", None)
    real_import = importlib.import_module
    calls: list[str] = []

    def failing_once(name: str) -> object:
        calls.append(name)
        if len(calls) == 1:
            raise ImportError(name)
        return real_import(name)

    monkeypatch.setattr(otel_module.importlib, "import_module", failing_once)

    assert otel_module._load_otel() is None
    assert otel_module._load_otel() is not None


def test_the_plugin_stays_off_without_the_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    stub = type("Stub", (), {"available": False})()
    monkeypatch.setattr(otel_module, "_OTEL_SDK", stub)
    monkeypatch.setattr(otel_module, "_OTEL_STATE", None)

    plugin = otel_module.OpenTelemetryPlugin()

    assert plugin.enabled is False
    assert plugin.tracer is None
    plugin.on_event(build_event("di.resolve.start", payload={"dependency": "demo"}, context={}))


def test_a_disabled_plugin_does_not_load_the_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    def _boom() -> NoReturn:
        raise AssertionError("load should not be called when disabled")

    monkeypatch.setattr(otel_module, "_load_otel", _boom)
    plugin = otel_module.OpenTelemetryPlugin(enabled=False)
    assert plugin.enabled is False
    assert plugin.tracer is None


# ============================================================================
# Tests: spans
# ============================================================================


def test_a_resolution_inside_another_is_its_child(telemetry: Telemetry) -> None:
    outer: dict[str, object] = {}
    inner: dict[str, object] = {}

    telemetry.emit("di.resolve.start", outer, dependency="service", scope="request")
    telemetry.emit("di.resolve.start", inner, dependency="database", scope="request")
    telemetry.emit("di.resolve.end", inner, dependency="database", duration_ms=1.0)
    telemetry.emit("di.resolve.end", outer, dependency="service", duration_ms=2.0)

    parent = telemetry.span("di.resolve.service")
    child = telemetry.span("di.resolve.database")
    assert child.parent is not None
    assert child.parent.span_id == parent.context.span_id
    assert child.context.trace_id == parent.context.trace_id
    assert parent.status.status_code is StatusCode.OK
    assert telemetry.counts()["di.resolve.count"] == 2


def test_a_slow_resolution_keeps_its_event(telemetry: Telemetry) -> None:
    context: dict[str, object] = {}

    telemetry.emit("di.resolve.start", context, dependency="slow", scope="request")
    telemetry.emit("di.resolve.end", context, dependency="slow", duration_ms=8.0)

    span = telemetry.span("di.resolve.slow")
    (event,) = span.events
    assert event.name == "slow_dependency"
    assert event.attributes == {"di.threshold_ms": 5.0, "di.actual_ms": 8.0, "di.overhead": 3.0}
    assert span.attributes["di.duration_ms"] == 8.0
    assert telemetry.counts()["di.resolve.slow"] == 1


def test_a_span_carries_only_attributes_with_values(telemetry: Telemetry) -> None:
    context: dict[str, object] = {"registry_version": 3, "run_id": "run-1"}

    telemetry.emit("di.resolve.start", context, dependency="demo", scope="request")
    telemetry.emit("di.resolve.end", context, dependency="demo", duration_ms=1.0)

    attributes = dict(telemetry.span("di.resolve.demo").attributes)
    assert attributes["di.registry_version"] == 3
    assert attributes["di.run_id"] == "run-1"
    assert attributes["di.map_backend"] == "unknown"
    assert "di.graph_version" not in attributes


def test_a_failed_resolution_ends_its_span_as_an_error(telemetry: Telemetry) -> None:
    outer: dict[str, object] = {}
    inner: dict[str, object] = {}

    telemetry.emit("di.resolve.start", outer, dependency="service", scope="request")
    telemetry.emit("di.resolve.start", inner, dependency="database", scope="request")
    telemetry.emit("di.resolve.error", inner, dependency="database", error="boom", error_code="E1")
    telemetry.emit("di.resolve.error", outer, dependency="service", error="boom")

    span = telemetry.span("di.resolve.database")
    assert span.status.status_code is StatusCode.ERROR
    assert span.status.description == "boom"
    assert span.attributes["di.error_code"] == "E1"
    assert [event.name for event in span.events] == ["exception"]
    assert span.parent is not None
    assert span.parent.span_id == telemetry.span("di.resolve.service").context.span_id
    assert telemetry.counts()["di.resolve.error"] == 2


def test_a_computation_inside_a_scope_is_its_child(telemetry: Telemetry) -> None:
    context: dict[str, object] = {}

    telemetry.emit("di.scope.enter", {}, scope="request", bindings=["a", "b"])
    telemetry.emit("di.computation.start", context, computation="work")
    telemetry.emit("di.computation.end", context, computation="work", duration_ms=1.5)
    telemetry.emit(
        "di.scope.exit",
        {},
        scope="request",
        stats={"duration_ms": 3.0, "instances_created": 2},
    )

    scope = telemetry.span("di.scope.request")
    computation = telemetry.span("di.computation")
    assert computation.parent is not None
    assert computation.parent.span_id == scope.context.span_id
    assert computation.attributes["di.duration_ms"] == 1.5
    assert scope.attributes["di.bindings_count"] == 2
    assert scope.attributes["di.instances_created"] == 2
    assert scope.status.status_code is StatusCode.OK


def test_end_events_without_a_start_open_nothing(telemetry: Telemetry) -> None:
    telemetry.emit("di.resolve.end", {}, dependency="demo", duration_ms=1.0)
    telemetry.emit("di.resolve.error", {}, dependency="demo", error="boom")
    telemetry.emit("di.computation.end", {}, computation="work", duration_ms=1.0)
    telemetry.emit("di.scope.exit", {}, scope="request", stats={})
    telemetry.emit("di.unknown.event", {})

    assert telemetry.spans.get_finished_spans() == ()
    assert telemetry.counts()["di.resolve.count"] == 1


class Database:
    pass


class Service:
    def __init__(self, database: Inject[Database]) -> None:
        self.database = database


def test_an_injector_run_gives_nested_spans_with_its_run_id(telemetry: Telemetry) -> None:
    hooks = HookManager()
    hooks.register(telemetry.plugin)
    injector = Injector(hooks=hooks)
    injector.register(Database, scope=Scope.TRANSIENT)
    injector.register(Service, scope=Scope.TRANSIENT)

    with event_context(run_id="run-7"), injector.scope():
        injector.resolve(Service)

    resolutions = [
        span for span in telemetry.spans.get_finished_spans() if span.name.startswith("di.resolve.")
    ]
    (scope,) = [
        span for span in telemetry.spans.get_finished_spans() if span.name.startswith("di.scope.")
    ]
    (outer,) = [span for span in resolutions if span.name.endswith("Service")]
    (inner,) = [span for span in resolutions if span.name.endswith("Database")]
    assert inner.parent is not None
    assert inner.parent.span_id == outer.context.span_id
    assert outer.parent is not None
    assert outer.parent.span_id == scope.context.span_id
    assert {span.attributes["di.run_id"] for span in resolutions} == {"run-7"}


class Slow:
    def __init__(self) -> None:
        time.sleep(0.02)


def test_a_slow_resolution_through_the_injector_keeps_its_event(telemetry: Telemetry) -> None:
    hooks = HookManager()
    hooks.register(telemetry.plugin)
    injector = Injector(hooks=hooks)
    injector.register(Slow, scope=Scope.TRANSIENT)

    injector.resolve(Slow)

    span = telemetry.span("di.resolve.Slow")
    (event,) = span.events
    assert event.name == "slow_dependency"
    assert event.attributes["di.actual_ms"] >= telemetry.plugin.slow_threshold_ms
    assert telemetry.counts()["di.resolve.slow"] == 1


def test_spans_nest_under_the_applications_current_span(telemetry: Telemetry) -> None:
    hooks = HookManager()
    hooks.register(telemetry.plugin)
    injector = Injector(hooks=hooks)
    injector.register(Database, scope=Scope.TRANSIENT)
    tracer = TracerProvider().get_tracer("application")

    with tracer.start_as_current_span("application.request") as application:
        injector.resolve(Database)

    (span,) = telemetry.spans.get_finished_spans()
    assert span.name.endswith("Database")
    assert span.parent is not None
    assert span.parent.span_id == application.get_span_context().span_id


def test_two_plugins_on_one_hook_manager_keep_their_own_spans(telemetry: Telemetry) -> None:
    second = Telemetry(otel_module.OpenTelemetryPlugin(slow_threshold_ms=5.0))
    hooks = HookManager()
    hooks.register(telemetry.plugin)
    hooks.register(second.plugin)
    injector = Injector(hooks=hooks)
    injector.register(Database, scope=Scope.TRANSIENT)
    injector.register(Service, scope=Scope.TRANSIENT)

    with injector.scope():
        injector.resolve(Service)

    for store in (telemetry, second):
        names = sorted(span.name.rsplit(".", 1)[-1] for span in store.spans.get_finished_spans())
        assert names == ["Database", "Service", "request"]
        scope = store.span("di.scope.request")
        assert scope.status.status_code is StatusCode.OK


def test_a_scope_that_fails_to_enter_leaves_no_current_span(telemetry: Telemetry) -> None:
    hooks = HookManager()
    hooks.register(telemetry.plugin)

    @contextmanager
    def failing(**_bindings: object) -> Iterator[object]:
        raise RuntimeError("entry failed")
        yield  # pragma: no cover - the generator raises before it yields

    scope = scope_context_base(
        hooks, 1, 1, scope_name="request", enter_scope=failing, backend_info={}, bindings={}
    )
    with pytest.raises(RuntimeError, match="entry failed"), scope:
        pass  # pragma: no cover - the scope never enters

    assert telemetry.spans.get_finished_spans() == ()


# ============================================================================
# Tests: helpers
# ============================================================================


def test_backend_label() -> None:
    assert otel_module._backend_label({}) == "unknown"
    assert otel_module._backend_label({"backend.map": {"selected": "immutables"}}) == "immutables"


def test_context_attributes_includes_ids() -> None:
    attrs = otel_module._context_attributes(
        {
            "correlation_id": "corr",
            "run_id": "run",
            "scope_id": "scope",
            "trace_id": "trace",
            "span_id": "span",
        }
    )
    assert attrs == {
        "di.correlation_id": "corr",
        "di.run_id": "run",
        "di.scope_id": "scope",
        "di.trace_id": "trace",
        "di.span_id": "span",
    }
