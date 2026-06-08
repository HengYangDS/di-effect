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
_DEFAULT_LABELS = ('label', 'status')
_COUNTER_LABELS = {
    'di_dependency_calls': ('dependency', 'status'),
    'di_computation_calls': ('computation', 'status'),
}
_HISTOGRAM_LABELS = {
    'di_dependency_duration_ms': ('dependency', 'status'),
    'di_computation_duration_ms': ('computation', 'status'),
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
            _PROMETHEUS.require('MetricsCollector') if available else None
        )

    def _get_counter(self, name: str, documentation: str = '') -> DynamicValue | None:
        """Return counter."""
        if not self._available or self._prometheus is None:
            return None
        labelnames = _COUNTER_LABELS.get(name, _DEFAULT_LABELS)
        if name not in self.counters:
            self.counters[name] = self._prometheus.Counter(
                name,
                documentation or f'Counter for {name}',
                labelnames=labelnames,
            )
        return self.counters[name]

    def _get_histogram(self, name: str, documentation: str = '') -> DynamicValue | None:
        """Return histogram."""
        if not self._available or self._prometheus is None:
            return None
        labelnames = _HISTOGRAM_LABELS.get(name, _DEFAULT_LABELS)
        if name not in self.histograms:
            self.histograms[name] = self._prometheus.Histogram(
                name,
                documentation or f'Histogram for {name}',
                labelnames=labelnames,
            )
        return self.histograms[name]

    def increment(
        self, metric_name: str, tags: dict | None = None, documentation: str = ''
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
        documentation: str = '',
    ) -> None:
        """Record a duration in a histogram metric."""
        histogram = self._get_histogram(metric_name, documentation)
        if histogram is not None:
            histogram.labels(**(tags or {})).observe(duration_ms)


def get_metrics_collector() -> MetricsCollector:
    """Return a shared MetricsCollector instance."""
    collector = globals().get('_metrics_collector')
    if collector is None:
        collector = MetricsCollector()
        globals()['_metrics_collector'] = collector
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
    def on_event(self, event: EventEnvelope) -> None:  # noqa: C901
        """Handle hook events and emit metrics."""
        if not self.enabled or self.collector is None:
            return
        name = event.name
        payload = event.payload
        if name.startswith('di.resolve.'):
            label = payload.get('dependency')
            if not label:
                return
            if name.endswith('start'):
                status = 'started'
                self.collector.increment(
                    'di_dependency_calls',
                    tags={'dependency': label, 'status': status},
                )
                return
            if name.endswith('end'):
                status = 'success'
                self.collector.increment(
                    'di_dependency_calls',
                    tags={'dependency': label, 'status': status},
                )
                duration_ms = payload.get('duration_ms')
                if isinstance(duration_ms, (int, float)):
                    self.collector.record_duration(
                        'di_dependency_duration_ms',
                        float(duration_ms),
                        tags={'dependency': label, 'status': status},
                    )
                return
            if name.endswith('error'):
                self.collector.increment(
                    'di_dependency_calls',
                    tags={'dependency': label, 'status': 'error'},
                )
                return
        if name.startswith('di.computation.'):
            label = payload.get('computation')
            if not label:
                return
            if name.endswith('start'):
                self.collector.increment(
                    'di_computation_calls',
                    tags={'computation': label, 'status': 'started'},
                )
                return
            if name.endswith('end'):
                self.collector.increment(
                    'di_computation_calls',
                    tags={'computation': label, 'status': 'success'},
                )
                duration_ms = payload.get('duration_ms')
                if isinstance(duration_ms, (int, float)):
                    self.collector.record_duration(
                        'di_computation_duration_ms',
                        float(duration_ms),
                        tags={'computation': label, 'status': 'success'},
                    )

    def manifest(self) -> PluginManifest:
        """Return plugin manifest metadata."""
        return PluginManifest(
            name='metrics.prometheus',
            plugin_type='observability',
            capabilities=(
                'hooks.on_event',
                'metrics',
                'metrics.prometheus',
            ),
            events=(
                'di.resolve.start',
                'di.resolve.end',
                'di.resolve.error',
                'di.computation.start',
                'di.computation.end',
            ),
        )


# ============================================================================
# Module State
# ============================================================================

_metrics_collector: MetricsCollector | None = None
