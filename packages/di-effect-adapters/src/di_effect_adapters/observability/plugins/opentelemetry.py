"""OpenTelemetry integration plugin for di-effect hooks.

Responsibility: Adapt openTelemetry integration plugin for di-effect hooks.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import contextvars
import time
from typing import Any
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_adapters.observability.manifest import PluginManifest
from di_effect_core.exceptions.optional import DependencyError
from di_effect_core.hooks import hookimpl
from di_effect_core.optional import optional
from di_effect_core.optional import optional_available

# ============================================================================
# Dependency Guard
# ============================================================================

_OTEL = optional('opentelemetry-api', import_path='opentelemetry')
_OTEL_SDK = optional('opentelemetry-sdk', import_path='opentelemetry.sdk')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenTelemetryPlugin',
]

# ============================================================================
# Types and Constants
# ============================================================================

_OtelState = Tuple[Optional[Any], Optional[Any], Optional[Any], Optional[Any]]

_OTEL_STATE = None  # type: Optional[_OtelState]

# ============================================================================
# Public API
# ============================================================================


class OpenTelemetryPlugin:
    """OpenTelemetry integration plugin."""

    def __init__(
        self,
        service_name: str = 'di-effect-core',
        slow_threshold_ms: float = 100.0,
        enabled: bool = True,
    ) -> None:
        """Initialize the OpenTelemetry plugin.

        Args:
            service_name (str): Service name for telemetry.
            slow_threshold_ms (float): Threshold for slow resolve metrics.
            enabled (bool): Whether to enable the plugin.
        """
        self.service_name = service_name
        self.slow_threshold_ms = slow_threshold_ms
        self.enabled = False
        self._status_cls: Optional[Any] = None
        self._status_code_cls: Optional[Any] = None
        self.tracer: Optional[Any] = None
        self.resolve_counter: Optional[Any] = None
        self.resolve_duration: Optional[Any] = None
        self.slow_resolve_counter: Optional[Any] = None
        self.resolve_error_counter: Optional[Any] = None
        self._handlers = {
            'di.resolve.start': self._handle_resolve_start,
            'di.resolve.end': self._handle_resolve_end,
            'di.resolve.error': self._handle_resolve_error,
            'di.computation.start': self._handle_computation_start,
            'di.computation.end': self._handle_computation_end,
            'di.scope.enter': self._handle_scope_enter,
            'di.scope.exit': self._handle_scope_exit,
        }

        if not enabled:
            return

        metrics, trace, status_cls, status_code_cls = _load_otel()
        self.enabled = bool(
            metrics is not None
            and trace is not None
            and status_cls is not None
            and status_code_cls is not None
        )
        self._status_cls = status_cls if self.enabled else None
        self._status_code_cls = status_code_cls if self.enabled else None

        if self.enabled and metrics is not None and trace is not None:
            self.tracer = trace.get_tracer(__name__)
            meter = metrics.get_meter(__name__)
            self.resolve_counter = meter.create_counter('di.resolve.count')
            self.resolve_duration = meter.create_histogram('di.resolve.duration', unit='ms')
            self.slow_resolve_counter = meter.create_counter('di.resolve.slow')
            self.resolve_error_counter = meter.create_counter('di.resolve.error')
        else:
            self.tracer = None
            self.resolve_counter = None
            self.resolve_duration = None
            self.slow_resolve_counter = None
            self.resolve_error_counter = None

    @hookimpl
    def on_event(self, event: Any) -> None:
        """Handle hook events and emit telemetry.

        Args:
            event (Any): Hook event envelope to translate into telemetry.
        """
        if not self.enabled:
            return
        handler = self._handlers.get(event.name)
        if handler is not None:
            handler(event)

    def manifest(self) -> PluginManifest:
        """Return plugin manifest metadata.

        Returns:
            PluginManifest: Plugin manifest metadata.
        """
        return PluginManifest(
            name='opentelemetry',
            plugin_type='observability',
            capabilities=(
                'hooks.on_event',
                'tracing',
                'metrics',
                'opentelemetry',
            ),
            events=(
                'di.resolve.start',
                'di.resolve.end',
                'di.resolve.error',
                'di.computation.start',
                'di.computation.end',
                'di.scope.enter',
                'di.scope.exit',
            ),
        )

    def _handle_resolve_start(self, event: Any) -> None:
        """Handle resolve-start events.

        Args:
            event (Any): Hook event envelope for resolve start.
        """
        tracer = self.tracer
        if tracer is None:
            return
        payload = event.payload
        context = event.context
        label = payload.get('dependency')
        scope_name = payload.get('scope') or 'unknown'
        attributes = {
            'di.scope': scope_name,
            'di.dependency': label,
            'di.registry_version': context.get('registry_version'),
            'di.graph_version': context.get('graph_version'),
            'di.map_backend': _backend_label(context),
            'di.event_schema_version': event.schema_version,
        }
        attributes.update(_context_attributes(context))
        span = tracer.start_span(f'di.resolve.{label}', attributes=attributes)
        context['_otel_span'] = span
        context['_otel_start_time'] = time.perf_counter()

    def _handle_resolve_end(self, event: Any) -> None:
        """Handle resolve-end events.

        Args:
            event (Any): Hook event envelope for resolve completion.
        """
        status_cls = self._status_cls
        status_code_cls = self._status_code_cls
        if status_cls is None or status_code_cls is None:
            return
        resolve_counter = self.resolve_counter
        resolve_duration = self.resolve_duration
        slow_resolve_counter = self.slow_resolve_counter
        if resolve_counter is None or resolve_duration is None or slow_resolve_counter is None:
            return
        payload = event.payload
        context = event.context
        duration_ms = payload.get('duration_ms')
        span: Optional[Any] = context.get('_otel_span')
        if span and duration_ms is not None:
            span.set_status(status_cls(status_code_cls.OK))
            span.set_attribute('di.duration_ms', duration_ms)
            span.end()

        label = payload.get('dependency')
        if not label or duration_ms is None:
            return
        resolve_counter.add(1, attributes={'di.dependency': label})
        resolve_duration.record(duration_ms, attributes={'di.dependency': label})
        if duration_ms >= self.slow_threshold_ms:
            slow_resolve_counter.add(1, attributes={'di.dependency': label})
            if span:
                span.add_event(
                    'slow_dependency',
                    attributes={
                        'di.threshold_ms': self.slow_threshold_ms,
                        'di.actual_ms': duration_ms,
                        'di.overhead': duration_ms - self.slow_threshold_ms,
                    },
                )

    def _handle_resolve_error(self, event: Any) -> None:
        """Handle resolve-error events.

        Args:
            event (Any): Hook event envelope for resolve failure.
        """
        status_cls = self._status_cls
        status_code_cls = self._status_code_cls
        resolve_error_counter = self.resolve_error_counter
        if status_cls is None or status_code_cls is None or resolve_error_counter is None:
            return
        payload = event.payload
        context = event.context
        error_message = payload.get('error')
        span: Optional[Any] = context.get('_otel_span')
        if not span:
            return
        span.set_status(status_cls(status_code_cls.ERROR, str(error_message)))
        error_code = payload.get('error_code')
        if error_code:
            span.set_attribute('di.error_code', error_code)
        span.record_exception(RuntimeError(str(error_message)))
        span.end()
        label = payload.get('dependency')
        if label:
            resolve_error_counter.add(1, attributes={'di.dependency': label})

    def _handle_computation_start(self, event: Any) -> None:
        """Handle computation-start events.

        Args:
            event (Any): Hook event envelope for computation start.
        """
        tracer = self.tracer
        if tracer is None:
            return
        context = event.context
        span = tracer.start_span(
            'di.computation',
            attributes=_merge_attributes(
                _context_attributes(context),
                {'di.event_schema_version': event.schema_version},
            ),
        )
        event.context['_otel_comp_span'] = span

    def _handle_computation_end(self, event: Any) -> None:
        """Handle computation-end events.

        Args:
            event (Any): Hook event envelope for computation completion.
        """
        status_cls = self._status_cls
        status_code_cls = self._status_code_cls
        if status_cls is None or status_code_cls is None:
            return
        duration_ms = event.payload.get('duration_ms')
        span: Optional[Any] = event.context.get('_otel_comp_span')
        if span and duration_ms is not None:
            span.set_status(status_cls(status_code_cls.OK))
            span.set_attribute('di.duration_ms', duration_ms)
            span.end()

    def _handle_scope_enter(self, event: Any) -> None:
        """Handle scope-enter events.

        Args:
            event (Any): Hook event envelope for scope entry.
        """
        tracer = self.tracer
        if tracer is None:
            return
        payload = event.payload
        context = event.context
        scope_name = payload.get('scope') or 'unknown'
        bindings = payload.get('bindings') or []
        attributes = {
            'di.scope': scope_name,
            'di.bindings_count': len(bindings),
            'di.registry_version': context.get('registry_version'),
            'di.graph_version': context.get('graph_version'),
            'di.map_backend': _backend_label(context),
            'di.event_schema_version': event.schema_version,
        }
        attributes.update(_context_attributes(context))
        span = tracer.start_span(f'di.scope.{scope_name}', attributes=attributes)
        stack = _scope_span_stack.get()
        cast(Any, _scope_span_stack).set((*stack, span))

    def _handle_scope_exit(self, event: Any) -> None:
        """Handle scope-exit events.

        Args:
            event (Any): Hook event envelope for scope exit.
        """
        status_cls = self._status_cls
        status_code_cls = self._status_code_cls
        if status_cls is None or status_code_cls is None:
            return
        payload = event.payload
        stats = payload.get('stats') or {}
        stack = _scope_span_stack.get()
        if not stack:
            return
        span = stack[-1]
        _scope_span_stack.set(stack[:-1])
        if not span:
            return
        span.set_status(status_cls(status_code_cls.OK))
        span.set_attribute('di.scope', payload.get('scope'))
        span.set_attribute('di.duration_ms', stats.get('duration_ms'))
        span.set_attribute('di.instances_created', stats.get('instances_created'))
        span.set_attribute('di.bindings_count', stats.get('bindings_count'))
        span.end()


# ============================================================================
# Private Helpers
# ============================================================================


def _load_otel() -> _OtelState:
    """Load OpenTelemetry runtime handles.

    Returns:
        _OtelState: Cached OpenTelemetry metrics, trace, status, and status-code handles.
    """
    global _OTEL_STATE  # noqa: PLW0603 - module cache
    if _OTEL_STATE is not None:
        return _OTEL_STATE
    try:
        if not optional_available(_OTEL) or not optional_available(_OTEL_SDK):
            cached = (None, None, None, None)
            _OTEL_STATE = cached
            return cached
        otel = _OTEL.require('opentelemetry')
        _OTEL_SDK.require('opentelemetry-sdk')
        trace = otel.trace
        cached = (otel.metrics, trace, trace.Status, trace.StatusCode)
    except (AttributeError, DependencyError, TypeError, ValueError):
        cached = (None, None, None, None)
    _OTEL_STATE = cached
    return cached


def _backend_label(context: dict) -> str:
    """Return backend label.

    Args:
        context (dict): Event context mapping that may contain backend metadata.

    Returns:
        str: Selected backend label.
    """
    info = context.get('backend.map')
    if not isinstance(info, dict):
        return 'unknown'
    selected = info.get('selected') or 'unknown'
    return str(selected)


def _merge_attributes(base: Mapping[str, object], extra: Mapping[str, object]) -> dict:
    """Merge telemetry attribute mappings.

    Args:
        base (Mapping[str, object]): Base attribute mapping.
        extra (Mapping[str, object]): Extra attributes that should override base keys.

    Returns:
        dict: Merged telemetry attribute mapping.
    """
    merged = dict(base)
    merged.update(extra)
    return merged


def _context_attributes(context: Mapping[str, object]) -> dict:
    """Return context attributes.

    Args:
        context (Mapping[str, object]): Event context mapping.

    Returns:
        dict: Telemetry attributes derived from common context keys.
    """
    attrs = {}
    for key in ('correlation_id', 'run_id', 'scope_id', 'trace_id', 'span_id'):
        value = context.get(key)
        if value:
            attrs[f'di.{key}'] = value
    return attrs


# ============================================================================
# Module State
# ============================================================================

_scope_span_stack = contextvars.ContextVar('di_effect_scope_span_stack', default=())  # type: contextvars.ContextVar[Tuple[Any, ...]]
