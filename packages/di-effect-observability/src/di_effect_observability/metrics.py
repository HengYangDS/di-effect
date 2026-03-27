"""Metrics hook integration.

Responsibility: Expose metrics hooks and collectors for core.
Usage: Use to register metrics exporters.
Boundary: Does not run metrics servers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Optional

from di_effect_core.hooks.core import hookimpl
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available
from di_effect_observability.manifest import PluginManifest

Counter = Any
Histogram = Any

# ============================================================================
# Dependency Guard
# ============================================================================

_PROMETHEUS = optional('prometheus-client', import_path='prometheus_client')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MetricsCollector',
    'MetricsPlugin',
    'get_metrics_collector',
]

# ============================================================================
# Types and Constants
# ============================================================================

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
        self.counters: Dict[str, Counter] = {}
        self.histograms: Dict[str, Histogram] = {}
        available = optional_available(_PROMETHEUS)
        self._available = available
        self._prometheus = _PROMETHEUS.require('MetricsCollector') if available else None

    def _get_counter(self, name: str, documentation: str = '') -> Optional[Counter]:
        """Return counter.

        Args:
            name (str): Item name.
            documentation (str): Input documentation.

        Returns:
            Optional[Counter]: Computed result.
        """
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

    def _get_histogram(self, name: str, documentation: str = '') -> Optional[Histogram]:
        """Return histogram.

        Args:
            name (str): Item name.
            documentation (str): Input documentation.

        Returns:
            Optional[Histogram]: Computed result.
        """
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
        self, metric_name: str, tags: Optional[dict] = None, documentation: str = ''
    ) -> None:
        """Increment a counter metric.

        Args:
            metric_name (str): Metric name to increment.
            tags (Optional[dict]): Optional label mapping.
            documentation (str): Optional metric documentation override.
        """
        counter = self._get_counter(metric_name, documentation)
        if counter is not None:
            counter.labels(**(tags or {})).inc()

    def record_duration(
        self,
        metric_name: str,
        duration_ms: float,
        tags: Optional[dict] = None,
        documentation: str = '',
    ) -> None:
        """Record a duration in a histogram metric.

        Args:
            metric_name (str): Metric name to record.
            duration_ms (float): Duration value in milliseconds.
            tags (Optional[dict]): Optional label mapping.
            documentation (str): Optional metric documentation override.
        """
        histogram = self._get_histogram(metric_name, documentation)
        if histogram is not None:
            histogram.labels(**(tags or {})).observe(duration_ms)


def get_metrics_collector() -> MetricsCollector:
    """Return a shared MetricsCollector instance.

    Returns:
        MetricsCollector: MetricsCollector singleton.
    """
    collector = globals().get('_metrics_collector')
    if collector is None:
        collector = MetricsCollector()
        globals()['_metrics_collector'] = collector
    return collector


class MetricsPlugin:
    """Hook plugin emitting Prometheus metrics."""

    def __init__(self, collector: Optional[MetricsCollector] = None, enabled: bool = True) -> None:
        """Initialize the metrics plugin.

        Args:
            collector (Optional[MetricsCollector]): Optional MetricsCollector override.
            enabled (bool): Whether metrics are enabled.
        """
        self.enabled = bool(enabled)
        self.collector: Optional[MetricsCollector] = None
        if self.enabled:
            self.collector = collector or get_metrics_collector()
            self.enabled = optional_available(_PROMETHEUS)
        else:
            self.collector = collector

    @hookimpl
    def on_event(self, event: Any) -> None:  # noqa: C901
        """Handle hook events and emit metrics.

        Args:
            event (Any): Hook event payload.
        """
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
        """Return plugin manifest metadata.

        Returns:
            PluginManifest: PluginManifest describing the metrics plugin.
        """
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

_metrics_collector: Optional['MetricsCollector'] = None
