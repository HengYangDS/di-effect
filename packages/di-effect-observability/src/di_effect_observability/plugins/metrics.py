"""Metrics hook integration.

Responsibility: Expose metrics hooks and collectors for core.
Usage: Use to register metrics exporters.
Boundary: Does not run metrics servers.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from typing import TYPE_CHECKING

from di_effect_core.events.names import COMPUTATION_END
from di_effect_core.events.names import COMPUTATION_START
from di_effect_core.events.names import RESOLVE_END
from di_effect_core.events.names import RESOLVE_ERROR
from di_effect_core.events.names import RESOLVE_START
from di_effect_core.hooks.core import hookimpl
from di_effect_core.optional.core import optional_available
from di_effect_observability.plugins.manifest import PluginManifest
from di_effect_observability.runtime.integrations.dependencies import (
    observability_optional_dependency,
)
from di_effect_observability.runtime.integrations.registry import DEPENDENCY_PROMETHEUS

if TYPE_CHECKING:
    from di_effect_core.events.envelope import EventEnvelope
    from di_effect_core.typing.dynamic import DynamicValue

# ============================================================================
# Types and Constants
# ============================================================================

_PROMETHEUS = observability_optional_dependency(DEPENDENCY_PROMETHEUS)
_DEFAULT_LABELS = ("label", "status")
_COUNTER_LABELS = {
    "di_dependency_calls": ("dependency", "status"),
    "di_computation_calls": ("computation", "status"),
}
_HISTOGRAM_LABELS = {
    "di_dependency_duration_ms": ("dependency", "status"),
    "di_computation_duration_ms": ("computation", "status"),
}
# Each counted event: the payload field that labels it, the metric family and the status it records.
_EVENT_ROUTES: dict[str, tuple[str, str, str]] = {
    RESOLVE_START: ("dependency", "di_dependency", "started"),
    RESOLVE_END: ("dependency", "di_dependency", "success"),
    RESOLVE_ERROR: ("dependency", "di_dependency", "error"),
    COMPUTATION_START: ("computation", "di_computation", "started"),
    COMPUTATION_END: ("computation", "di_computation", "success"),
}

# ============================================================================
# Public API
# ============================================================================


class MetricsCollector:
    """Collector wrapper for Prometheus metrics."""

    def __init__(self) -> None:
        """Initialize metric collectors and optional Prometheus backend."""
        self.counters: dict[str, DynamicValue] = {}
        self.histograms: dict[str, DynamicValue] = {}
        available = optional_available(_PROMETHEUS)
        self._available = available
        self._prometheus: DynamicValue | None = (
            _PROMETHEUS.require("MetricsCollector") if available else None
        )

    def _get_counter(self, name: str, documentation: str = "") -> DynamicValue | None:
        """Return counter."""
        if not self._available or self._prometheus is None:
            return None
        labelnames = _COUNTER_LABELS.get(name, _DEFAULT_LABELS)
        if name not in self.counters:
            self.counters[name] = self._prometheus.Counter(
                name,
                documentation or f"Counter for {name}",
                labelnames=labelnames,
            )
        return self.counters[name]

    def _get_histogram(self, name: str, documentation: str = "") -> DynamicValue | None:
        """Return histogram."""
        if not self._available or self._prometheus is None:
            return None
        labelnames = _HISTOGRAM_LABELS.get(name, _DEFAULT_LABELS)
        if name not in self.histograms:
            self.histograms[name] = self._prometheus.Histogram(
                name,
                documentation or f"Histogram for {name}",
                labelnames=labelnames,
            )
        return self.histograms[name]

    def increment(
        self, metric_name: str, tags: dict | None = None, documentation: str = ""
    ) -> None:
        """Increment a counter metric."""
        counter = self._get_counter(metric_name, documentation)
        if counter is not None:
            counter.labels(**(tags or {})).inc()

    def record_duration(
        self,
        metric_name: str,
        duration_ms: float,
        tags: dict | None = None,
        documentation: str = "",
    ) -> None:
        """Record a duration in a histogram metric."""
        histogram = self._get_histogram(metric_name, documentation)
        if histogram is not None:
            histogram.labels(**(tags or {})).observe(duration_ms)


def get_metrics_collector() -> MetricsCollector:
    """Return a shared MetricsCollector instance."""
    collector = globals().get("_metrics_collector")
    if collector is None:
        collector = MetricsCollector()
        globals()["_metrics_collector"] = collector
    return collector


class MetricsPlugin:
    """Hook plugin emitting Prometheus metrics."""

    def __init__(self, collector: MetricsCollector | None = None, enabled: bool = True) -> None:
        """Initialize the metrics plugin."""
        self.enabled = bool(enabled)
        self.collector: MetricsCollector | None = None
        if self.enabled:
            self.collector = collector or get_metrics_collector()
            self.enabled = optional_available(_PROMETHEUS)
        else:
            self.collector = collector

    @hookimpl
    def on_event(self, event: EventEnvelope) -> None:
        """Handle hook events and emit metrics."""
        route = _EVENT_ROUTES.get(event.name)
        if not self.enabled or self.collector is None or route is None:
            return
        field, family, status = route
        label = event.payload.get(field)
        if not label:
            return
        tags = {field: label, "status": status}
        self.collector.increment(f"{family}_calls", tags=tags)
        duration_ms = event.payload.get("duration_ms")
        if status == "success" and isinstance(duration_ms, (int, float)):
            self.collector.record_duration(f"{family}_duration_ms", float(duration_ms), tags=tags)

    def manifest(self) -> PluginManifest:
        """Return plugin manifest metadata."""
        return PluginManifest(
            name="metrics.prometheus",
            plugin_type="observability",
            capabilities=(
                "hooks.on_event",
                "metrics",
                "metrics.prometheus",
            ),
            events=tuple(_EVENT_ROUTES),
        )


# ============================================================================
# Module State
# ============================================================================

_metrics_collector: MetricsCollector | None = None
