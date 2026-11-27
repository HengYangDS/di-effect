"""Tests for di_effect_observability.plugins.metrics."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_observability.plugins.metrics as metrics_module
from di_effect_core.events.envelope import build_event

# ============================================================================
# Fakes
# ============================================================================


class DummyCounter:
    def __init__(self, name: object, documentation: object, labelnames: object) -> None:
        self.name = name
        self.documentation = documentation
        self.labelnames = labelnames
        self.calls = []

    def labels(self, **labels: object) -> object:
        self.calls.append(("labels", labels))
        return self

    def inc(self) -> None:
        self.calls.append(("inc", None))


class DummyHistogram:
    def __init__(self, name: object, documentation: object, labelnames: object) -> None:
        self.name = name
        self.documentation = documentation
        self.labelnames = labelnames
        self.calls = []

    def labels(self, **labels: object) -> object:
        self.calls.append(("labels", labels))
        return self

    def observe(self, value: object) -> None:
        self.calls.append(("observe", value))


class DummyPrometheus:
    Counter = DummyCounter
    Histogram = DummyHistogram
    available = True

    @staticmethod
    def require(_feature: object) -> object:
        return DummyPrometheus


class DummyCollector:
    def __init__(self) -> None:
        self.events = []

    def increment(
        self, metric_name: object, tags: object = None, documentation: object = ""
    ) -> None:
        self.events.append(("inc", metric_name, tags or {}, documentation))

    def record_duration(
        self,
        metric_name: object,
        duration_ms: object,
        tags: object = None,
        documentation: object = "",
    ) -> None:
        self.events.append(("dur", metric_name, duration_ms, tags or {}, documentation))


# ============================================================================
# Tests
# ============================================================================


def test_metrics_collector_records(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(metrics_module, "_PROMETHEUS", DummyPrometheus)
    collector = metrics_module.MetricsCollector()

    collector.increment("calls", tags={"label": "x", "status": "ok"})
    counter = collector.counters["calls"]
    assert ("labels", {"label": "x", "status": "ok"}) in counter.calls
    assert ("inc", None) in counter.calls
    collector.increment("calls", tags={"label": "x", "status": "ok"})
    assert collector.counters["calls"] is counter

    collector.record_duration("duration", 12.5, tags={"label": "x", "status": "ok"})
    histogram = collector.histograms["duration"]
    assert ("labels", {"label": "x", "status": "ok"}) in histogram.calls
    assert ("observe", 12.5) in histogram.calls
    collector.record_duration("duration", 1.5, tags={"label": "x", "status": "ok"})
    assert collector.histograms["duration"] is histogram


def test_metrics_collector_no_prometheus(monkeypatch: pytest.MonkeyPatch) -> None:
    class MissingPrometheus:
        available = False

    monkeypatch.setattr(metrics_module, "_PROMETHEUS", MissingPrometheus())
    collector = metrics_module.MetricsCollector()
    collector.increment("calls", tags={"label": "x", "status": "ok"})
    collector.record_duration("duration", 1.0, tags={"label": "x", "status": "ok"})
    assert collector.counters == {}
    assert collector.histograms == {}


def test_metrics_plugin_emits_events(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(metrics_module, "_PROMETHEUS", DummyPrometheus)
    collector = DummyCollector()
    plugin = metrics_module.MetricsPlugin(collector=collector, enabled=True)
    plugin.on_event(build_event("di.resolve.start", payload={"dependency": "demo"}))
    plugin.on_event(
        build_event("di.resolve.end", payload={"dependency": "demo", "duration_ms": 3.2})
    )
    plugin.on_event(
        build_event("di.resolve.error", payload={"dependency": "demo", "error": "boom"})
    )
    plugin.on_event(build_event("di.computation.start", payload={"computation": "work"}))
    plugin.on_event(
        build_event("di.computation.end", payload={"computation": "work", "duration_ms": 4.5})
    )

    statuses = [entry[2].get("status") for entry in collector.events if entry[0] == "inc"]
    assert "started" in statuses
    assert "success" in statuses
    assert "error" in statuses
    dep_keys = [
        entry[2].get("dependency")
        for entry in collector.events
        if entry[1] == "di_dependency_calls"
    ]
    comp_keys = [
        entry[2].get("computation")
        for entry in collector.events
        if entry[1] == "di_computation_calls"
    ]
    assert "demo" in dep_keys
    assert "work" in comp_keys


def test_metrics_plugin_disabled_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    class MissingPrometheus:
        available = False

    monkeypatch.setattr(metrics_module, "_PROMETHEUS", MissingPrometheus())
    plugin = metrics_module.MetricsPlugin(collector=DummyCollector(), enabled=True)
    assert plugin.enabled is False
    plugin.on_event(build_event("di.resolve.start", payload={"dependency": "demo"}))
    plugin.on_event(
        build_event("di.resolve.end", payload={"dependency": "demo", "duration_ms": 1.0})
    )
    plugin.on_event(
        build_event("di.resolve.error", payload={"dependency": "demo", "error": "boom"})
    )
    plugin.on_event(build_event("di.computation.start", payload={"computation": "work"}))
    plugin.on_event(
        build_event("di.computation.end", payload={"computation": "work", "duration_ms": 1.0})
    )


def test_metrics_plugin_ignores_missing_labels_and_non_numeric_duration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(metrics_module, "_PROMETHEUS", DummyPrometheus)
    collector = DummyCollector()
    plugin = metrics_module.MetricsPlugin(collector=collector, enabled=True)

    plugin.on_event(build_event("di.resolve.start", payload={}))
    plugin.on_event(
        build_event("di.resolve.end", payload={"dependency": "demo", "duration_ms": "na"})
    )
    plugin.on_event(
        build_event("di.resolve.error", payload={"dependency": "demo", "error": "boom"})
    )
    plugin.on_event(build_event("di.resolve.other", payload={"dependency": "demo"}))
    plugin.on_event(build_event("di.computation.start", payload={}))
    plugin.on_event(
        build_event("di.computation.end", payload={"computation": "work", "duration_ms": "na"})
    )
    plugin.on_event(build_event("di.computation.other", payload={"computation": "work"}))

    statuses = [entry[2].get("status") for entry in collector.events if entry[0] == "inc"]
    assert "error" in statuses
    assert not any(entry[0] == "dur" for entry in collector.events)


def test_metrics_plugin_disabled_without_collector() -> None:
    plugin = metrics_module.MetricsPlugin(enabled=False)
    assert plugin.enabled is False
    assert plugin.collector is None


def test_get_metrics_collector_returns_singleton(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(metrics_module, "_metrics_collector", None)
    collector = metrics_module.get_metrics_collector()
    assert collector is metrics_module.get_metrics_collector()
