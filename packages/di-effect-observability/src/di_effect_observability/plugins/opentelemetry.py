"""OpenTelemetry spans and metrics from di-effect's hook events.

Responsibility: open a span on each resolution, computation and scope under the plugin's newest open
span, or the application's current span, so that nested work becomes its child, and count and time
resolutions. The plugin never changes the current span.
Usage: register the plugin on an injector's hooks once the OpenTelemetry SDK is installed.
Boundary: the application configures the SDK's providers and exporters; this module reads only the
global tracer and meter.
"""

# ============================================================================
# Imports
# ============================================================================

import contextvars
import importlib
import time
from collections.abc import Callable
from collections.abc import Mapping
from collections.abc import MutableMapping
from collections.abc import Sized
from typing import NamedTuple
from typing import cast

from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.events.names import COMPUTATION_END
from di_effect_core.events.names import COMPUTATION_START
from di_effect_core.events.names import RESOLVE_END
from di_effect_core.events.names import RESOLVE_ERROR
from di_effect_core.events.names import RESOLVE_START
from di_effect_core.events.names import SCOPE_ENTER
from di_effect_core.events.names import SCOPE_EXIT
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.hooks.core import hookimpl
from di_effect_core.optional.core import optional_available
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_observability.plugins.manifest import PluginManifest
from di_effect_observability.runtime.integrations.dependencies import (
    observability_optional_dependency,
)
from di_effect_observability.runtime.integrations.registry import DEPENDENCY_OPENTELEMETRY_API
from di_effect_observability.runtime.integrations.registry import DEPENDENCY_OPENTELEMETRY_SDK

# ============================================================================
# Types and Constants
# ============================================================================

_OTEL = observability_optional_dependency(DEPENDENCY_OPENTELEMETRY_API)
_OTEL_SDK = observability_optional_dependency(DEPENDENCY_OPENTELEMETRY_SDK)


class _OtelState(NamedTuple):
    """The OpenTelemetry modules and classes that the plugin uses."""

    trace: DynamicValue
    metrics: DynamicValue
    status: DynamicValue
    status_code: DynamicValue


_OTEL_STATE: _OtelState | None = None

# ============================================================================
# Public API
# ============================================================================


class OpenTelemetryPlugin:
    """OpenTelemetry integration plugin."""

    def __init__(
        self,
        service_name: str = "di-effect-core",
        slow_threshold_ms: float = 100.0,
        enabled: bool = True,
    ) -> None:
        """Initialize the OpenTelemetry plugin."""
        self.service_name = service_name
        self.slow_threshold_ms = slow_threshold_ms
        self.enabled = False
        self._otel: _OtelState | None = None
        self._status_cls: DynamicValue | None = None
        self._status_code_cls: DynamicValue | None = None
        self.tracer: DynamicValue | None = None
        self.resolve_counter: DynamicValue | None = None
        self.resolve_duration: DynamicValue | None = None
        self.slow_resolve_counter: DynamicValue | None = None
        self.resolve_error_counter: DynamicValue | None = None
        # This instance's keys in the hook context and its own stacks of open spans, so that two
        # plugins on one hook manager never take each other's spans. A new span's parent is the
        # newest open span of this instance, or else the application's current span; the global
        # context is never changed, because the hooks call the plugins in the same order on start
        # and on end.
        prefix = f"_otel:{id(self)}"
        self._span_key = f"{prefix}:span"
        self._computation_key = f"{prefix}:computation"
        self._open_spans: contextvars.ContextVar[tuple[DynamicValue, ...]] = contextvars.ContextVar(
            f"{prefix}:open_spans", default=()
        )
        self._scope_spans: contextvars.ContextVar[tuple[DynamicValue, ...]] = (
            contextvars.ContextVar(f"{prefix}:scope_spans", default=())
        )
        self._handlers: dict[str, Callable[[EventEnvelope], None]] = {
            RESOLVE_START: self._handle_resolve_start,
            RESOLVE_END: self._handle_resolve_end,
            RESOLVE_ERROR: self._handle_resolve_error,
            COMPUTATION_START: self._handle_computation_start,
            COMPUTATION_END: self._handle_computation_end,
            SCOPE_ENTER: self._handle_scope_enter,
            SCOPE_EXIT: self._handle_scope_exit,
        }

        if not enabled:
            return

        otel = _load_otel()
        if otel is None:
            return
        self.enabled = True
        self._otel = otel
        self._status_cls = otel.status
        self._status_code_cls = otel.status_code
        self.tracer = otel.trace.get_tracer(__name__)
        meter = otel.metrics.get_meter(__name__)
        self.resolve_counter = meter.create_counter("di.resolve.count")
        self.resolve_duration = meter.create_histogram("di.resolve.duration", unit="ms")
        self.slow_resolve_counter = meter.create_counter("di.resolve.slow")
        self.resolve_error_counter = meter.create_counter("di.resolve.error")

    @hookimpl
    def on_event(self, event: EventEnvelope) -> None:
        """Handle hook events and emit telemetry."""
        if not self.enabled:
            return
        handler = self._handlers.get(event.name)
        if handler is not None:
            handler(event)

    def manifest(self) -> PluginManifest:
        """Return plugin manifest metadata."""
        return PluginManifest(
            name="opentelemetry",
            plugin_type="observability",
            capabilities=(
                "hooks.on_event",
                "tracing",
                "metrics",
                "opentelemetry",
            ),
            events=(
                RESOLVE_START,
                RESOLVE_END,
                RESOLVE_ERROR,
                COMPUTATION_START,
                COMPUTATION_END,
                SCOPE_ENTER,
                SCOPE_EXIT,
            ),
        )

    def _handle_resolve_start(self, event: EventEnvelope) -> None:
        """Handle resolve-start events."""
        tracer = self.tracer
        if tracer is None:
            return
        payload = event.payload
        context = _event_context(event)
        label = payload.get("dependency")
        scope_name = payload.get("scope") or "unknown"
        attributes = {
            "di.scope": scope_name,
            "di.dependency": label,
            "di.registry_version": context.get("registry_version"),
            "di.graph_version": context.get("graph_version"),
            "di.map_backend": _backend_label(context),
            "di.event_schema_version": event.schema_version,
        }
        attributes.update(_context_attributes(context))
        context[self._span_key] = self._open(tracer, f"di.resolve.{label}", attributes)
        context["_otel_start_time"] = time.perf_counter()

    def _handle_resolve_end(self, event: EventEnvelope) -> None:
        """Handle resolve-end events."""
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
        context = _event_context(event)
        duration_ms = _payload_number(payload, "duration_ms")
        span = self._close(context.pop(self._span_key, None))
        slow = duration_ms is not None and duration_ms >= self.slow_threshold_ms
        if span is not None:
            if slow and duration_ms is not None:
                span.add_event(
                    "slow_dependency",
                    attributes={
                        "di.threshold_ms": self.slow_threshold_ms,
                        "di.actual_ms": duration_ms,
                        "di.overhead": duration_ms - self.slow_threshold_ms,
                    },
                )
            span.set_status(status_cls(status_code_cls.OK))
            if duration_ms is not None:
                span.set_attribute("di.duration_ms", duration_ms)
            span.end()

        label = payload.get("dependency")
        if not label or duration_ms is None:
            return
        resolve_counter.add(1, attributes={"di.dependency": label})
        resolve_duration.record(duration_ms, attributes={"di.dependency": label})
        if slow:
            slow_resolve_counter.add(1, attributes={"di.dependency": label})

    def _handle_resolve_error(self, event: EventEnvelope) -> None:
        """Handle resolve-error events."""
        status_cls = self._status_cls
        status_code_cls = self._status_code_cls
        resolve_error_counter = self.resolve_error_counter
        if status_cls is None or status_code_cls is None or resolve_error_counter is None:
            return
        payload = event.payload
        context = _event_context(event)
        error_message = payload.get("error")
        span = self._close(context.pop(self._span_key, None))
        if span is None:
            return
        span.set_status(status_cls(status_code_cls.ERROR, str(error_message)))
        error_code = payload.get("error_code")
        if error_code:
            span.set_attribute("di.error_code", error_code)
        span.record_exception(RuntimeError(str(error_message)))
        span.end()
        label = payload.get("dependency")
        if label:
            resolve_error_counter.add(1, attributes={"di.dependency": label})

    def _handle_computation_start(self, event: EventEnvelope) -> None:
        """Handle computation-start events."""
        tracer = self.tracer
        if tracer is None:
            return
        context = _event_context(event)
        context[self._computation_key] = self._open(
            tracer,
            "di.computation",
            _merge_attributes(
                _context_attributes(context),
                {"di.event_schema_version": event.schema_version},
            ),
        )

    def _handle_computation_end(self, event: EventEnvelope) -> None:
        """Handle computation-end events."""
        status_cls = self._status_cls
        status_code_cls = self._status_code_cls
        if status_cls is None or status_code_cls is None:
            return
        duration_ms = event.payload.get("duration_ms")
        span = self._close(_event_context(event).pop(self._computation_key, None))
        if span is None:
            return
        span.set_status(status_cls(status_code_cls.OK))
        if duration_ms is not None:
            span.set_attribute("di.duration_ms", duration_ms)
        span.end()

    def _handle_scope_enter(self, event: EventEnvelope) -> None:
        """Handle scope-enter events."""
        tracer = self.tracer
        if tracer is None:
            return
        payload = event.payload
        context = _event_context(event)
        scope_name = payload.get("scope") or "unknown"
        bindings = payload.get("bindings")
        attributes = {
            "di.scope": scope_name,
            "di.bindings_count": len(bindings) if isinstance(bindings, Sized) else 0,
            "di.registry_version": context.get("registry_version"),
            "di.graph_version": context.get("graph_version"),
            "di.map_backend": _backend_label(context),
            "di.event_schema_version": event.schema_version,
        }
        attributes.update(_context_attributes(context))
        span = self._open(tracer, f"di.scope.{scope_name}", attributes)
        self._scope_spans.set((*self._scope_spans.get(), span))

    def _handle_scope_exit(self, event: EventEnvelope) -> None:
        """Handle scope-exit events."""
        status_cls = self._status_cls
        status_code_cls = self._status_code_cls
        if status_cls is None or status_code_cls is None:
            return
        payload = event.payload
        stats = _payload_mapping(payload, "stats")
        stack = self._scope_spans.get()
        if not stack:
            return
        span = stack[-1]
        self._close(span)
        self._scope_spans.set(stack[:-1])
        span.set_status(status_cls(status_code_cls.OK))
        exit_attributes = {
            "di.scope": payload.get("scope"),
            "di.duration_ms": stats.get("duration_ms"),
            "di.instances_created": stats.get("instances_created"),
            "di.bindings_count": stats.get("bindings_count"),
        }
        for key, value in _present(exit_attributes).items():
            span.set_attribute(key, value)
        span.end()

    def _open(
        self, tracer: DynamicValue, name: str, attributes: Mapping[str, object]
    ) -> DynamicValue:
        """Start a span under this instance's newest open span and keep it open."""
        stack = self._open_spans.get()
        parent = None
        if stack and self._otel is not None:
            parent = self._otel.trace.set_span_in_context(stack[-1])
        span = tracer.start_span(name, context=parent, attributes=_present(attributes))
        self._open_spans.set((*stack, span))
        return span

    def _close(self, span: object) -> DynamicValue | None:
        """Take a span off this instance's open spans and return it for its caller to end."""
        if span is None:
            return None
        self._open_spans.set(
            tuple(open_span for open_span in self._open_spans.get() if open_span is not span)
        )
        return _optional_dynamic(span)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_otel() -> _OtelState | None:
    """Return the OpenTelemetry modules once the API and the SDK import; a failure is not kept."""
    global _OTEL_STATE  # noqa: PLW0603
    if _OTEL_STATE is not None:
        return _OTEL_STATE
    if not optional_available(_OTEL) or not optional_available(_OTEL_SDK):
        return None
    try:
        _OTEL.require("opentelemetry")
        _OTEL_SDK.require("opentelemetry-sdk")
        trace = cast("DynamicValue", importlib.import_module("opentelemetry.trace"))
        state = _OtelState(
            trace=trace,
            metrics=cast("DynamicValue", importlib.import_module("opentelemetry.metrics")),
            status=trace.Status,
            status_code=trace.StatusCode,
        )
    except (AttributeError, DependencyError, ImportError):
        return None
    _OTEL_STATE = state
    return state


def _optional_dynamic(value: object) -> DynamicValue | None:
    """Return a dynamic value unless the source is None."""
    if value is None:
        return None
    return cast("DynamicValue", value)


def _event_context(event: EventEnvelope) -> MutableMapping[str, object]:
    """Return the mutable hook context carried by core event envelopes."""
    return cast("MutableMapping[str, object]", event.context)


def _backend_label(context: Mapping[str, object]) -> str:
    """Return backend label."""
    info = context.get("backend.map")
    if not isinstance(info, Mapping):
        return "unknown"
    selected = cast("Mapping[str, object]", info).get("selected") or "unknown"
    return str(selected)


def _payload_mapping(payload: Mapping[str, object], key: str) -> Mapping[str, object]:
    """Return one mapping payload value."""
    value = payload.get(key)
    if isinstance(value, Mapping):
        return cast("Mapping[str, object]", value)
    return {}


def _payload_number(payload: Mapping[str, object], key: str) -> float | None:
    """Return one numeric payload value."""
    value = payload.get(key)
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _merge_attributes(base: Mapping[str, object], extra: Mapping[str, object]) -> dict:
    """Merge telemetry attribute mappings."""
    merged = dict(base)
    merged.update(extra)
    return merged


def _present(attributes: Mapping[str, object]) -> dict[str, object]:
    """Return the attributes that carry a value; OpenTelemetry takes no `None`."""
    return {key: value for key, value in attributes.items() if value is not None}


def _context_attributes(context: Mapping[str, object]) -> dict:
    """Return context attributes."""
    attrs = {}
    for key in ("correlation_id", "run_id", "scope_id", "trace_id", "span_id"):
        value = context.get(key)
        if value:
            attrs[f"di.{key}"] = value
    return attrs
