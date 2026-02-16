"""Event envelope helpers for observability hooks."""

# ============================================================================
# Imports
# ============================================================================

import contextvars
import time
import uuid
from contextlib import contextmanager
from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.labels import comp_label
from di_effect_core.labels import dep_label

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'EventEnvelope',
    'EVENT_SCHEMA_VERSION',
    'SEVERITY_ERROR',
    'SEVERITY_INFO',
    'SEVERITY_WARNING',
    'build_event',
    'computation_event',
    'dependency_event',
    'event_context',
    'event_context_map',
    'current_event_context',
    'new_scope_id',
    'optional_event',
    'plan_cache_event',
    'plan_event',
    'scope_event',
]

# ============================================================================
# Types and Constants
# ============================================================================

SEVERITY_INFO = 'info'
SEVERITY_WARNING = 'warning'
SEVERITY_ERROR = 'error'
EVENT_SCHEMA_VERSION = 1

# ============================================================================
# Public API
# ============================================================================


@contextmanager
def event_context(
    *,
    correlation_id: Optional[object] = None,
    run_id: Optional[object] = None,
    scope_id: Optional[object] = None,
    trace_id: Optional[object] = None,
    span_id: Optional[object] = None,
):
    """Bind event context values for emitted envelopes."""
    tokens = []
    if correlation_id is not None:
        tokens.append((_correlation_id, _correlation_id.set(_coerce_context_id(correlation_id))))
    if run_id is not None:
        tokens.append((_run_id, _run_id.set(_coerce_context_id(run_id))))
    if scope_id is not None:
        tokens.append((_scope_id, _scope_id.set(_coerce_context_id(scope_id))))
    if trace_id is not None:
        tokens.append((_trace_id, _trace_id.set(_coerce_context_id(trace_id))))
    if span_id is not None:
        tokens.append((_span_id, _span_id.set(_coerce_context_id(span_id))))
    try:
        yield
    finally:
        for var, token in reversed(tokens):
            var.reset(token)


def current_event_context() -> Dict[str, object]:
    """Return the currently bound event context values."""
    context: Dict[str, object] = {}
    correlation = _correlation_id.get()
    if correlation is not None:
        context['correlation_id'] = correlation
    run_id = _run_id.get()
    if run_id is not None:
        context['run_id'] = run_id
    scope_id = _scope_id.get()
    if scope_id is not None:
        context['scope_id'] = scope_id
    trace_id = _trace_id.get()
    if trace_id is not None:
        context['trace_id'] = trace_id
    span_id = _span_id.get()
    if span_id is not None:
        context['span_id'] = span_id
    return context


def event_context_map(context: Optional[Mapping[str, object]] = None) -> Dict[str, object]:
    """Return a mutable event context with current bindings merged."""
    current = current_event_context()
    if context is None:
        return current
    if isinstance(context, dict):
        for key, value in current.items():
            context.setdefault(key, value)
        return context
    current.update(context)
    return current


def new_scope_id() -> str:
    """Generate a new scope identifier."""
    return uuid.uuid4().hex


@frozen
class EventEnvelope:
    """Standard event envelope for hooks."""

    name: str
    timestamp: float
    schema_version: int = EVENT_SCHEMA_VERSION
    severity: str = SEVERITY_INFO
    payload: Mapping[str, object] = field(factory=dict)
    context: Mapping[str, object] = field(factory=dict)
    tags: Tuple[str, ...] = field(factory=tuple)

    def to_dict(self) -> dict:
        return {
            'name': self.name,
            'timestamp': self.timestamp,
            'schema_version': self.schema_version,
            'severity': self.severity,
            'payload': dict(self.payload),
            'context': dict(self.context),
            'tags': list(self.tags),
        }


def build_event(
    name: str,
    *,
    severity: str = SEVERITY_INFO,
    payload: Optional[Mapping[str, object]] = None,
    context: Optional[Mapping[str, object]] = None,
    tags: Optional[Sequence[str]] = None,
    timestamp: Optional[float] = None,
    schema_version: Optional[int] = None,
) -> EventEnvelope:
    """Build a normalized event envelope."""
    merged_context = event_context_map(context)
    return EventEnvelope(
        name=name,
        timestamp=time.time() if timestamp is None else float(timestamp),
        schema_version=EVENT_SCHEMA_VERSION if schema_version is None else int(schema_version),
        severity=severity,
        payload=dict(payload or {}),
        context=merged_context,
        tags=tuple(tags or ()),
    )


def dependency_event(
    name: str,
    dep_type: Any,
    scope_name: str,
    context: Mapping[str, object],
    *,
    duration_ms: Optional[float] = None,
    error: Optional[Exception] = None,
) -> EventEnvelope:
    payload: Dict[str, object] = {
        'dependency': dep_label(dep_type),
        'scope': scope_name,
        'path': [],
        'backend': context.get('backend.map'),
    }
    path_value = context.get('path')
    if isinstance(path_value, Sequence):
        payload['path'] = list(path_value)
    if duration_ms is not None:
        payload['duration_ms'] = duration_ms
    if error is not None:
        payload['error'] = str(error)
        payload['error_type'] = type(error).__name__
        error_code = getattr(error, 'code', None)
        if error_code:
            payload['error_code'] = error_code
    severity = SEVERITY_ERROR if error is not None else SEVERITY_INFO
    return build_event(
        name,
        severity=severity,
        payload=payload,
        context=context,
        tags=('di', 'dependency'),
    )


def computation_event(
    name: str,
    computation: Any,
    context: Mapping[str, object],
    *,
    duration_ms: Optional[float] = None,
) -> EventEnvelope:
    payload: Dict[str, object] = {
        'computation': comp_label(computation),
    }
    if duration_ms is not None:
        payload['duration_ms'] = duration_ms
    return build_event(
        name,
        payload=payload,
        context=context,
        tags=('di', 'computation'),
    )


def plan_event(
    name: str,
    plan: Any,
    context: Mapping[str, object],
    *,
    duration_ms: Optional[float] = None,
    error: Optional[Exception] = None,
) -> EventEnvelope:
    payload: Dict[str, object] = {
        'plan_id': getattr(plan, 'plan_id', None),
        'computation': comp_label(getattr(plan, 'computation', plan)),
        'dependency_count': len(getattr(plan, 'dependencies', ()) or ()),
        'precompiled_count': len(getattr(plan, 'precompiled', ()) or ()),
        'lazy_count': len(getattr(plan, 'lazy', ()) or ()),
        'dynamic_count': len(getattr(plan, 'dynamic', ()) or ()),
    }
    if duration_ms is not None:
        payload['duration_ms'] = duration_ms
    if error is not None:
        payload['error'] = str(error)
        payload['error_type'] = type(error).__name__
        error_code = getattr(error, 'code', None)
        if error_code:
            payload['error_code'] = error_code
    severity = SEVERITY_ERROR if error is not None else SEVERITY_INFO
    return build_event(
        name,
        severity=severity,
        payload=payload,
        context=context,
        tags=('di', 'plan'),
    )


def plan_cache_event(
    name: str,
    context: Mapping[str, object],
    *,
    removed: int,
    remaining: int,
    mode: str,
    plan_ids: Optional[Sequence[str]] = None,
    reason: Optional[str] = None,
) -> EventEnvelope:
    payload: Dict[str, object] = {
        'removed': removed,
        'remaining': remaining,
        'mode': mode,
    }
    if plan_ids is not None:
        payload['plan_ids'] = list(plan_ids)
    if reason:
        payload['reason'] = reason
    return build_event(
        name,
        payload=payload,
        context=context,
        tags=('di', 'plan', 'cache'),
    )


def scope_event(
    name: str,
    scope_name: str,
    context: Mapping[str, object],
    *,
    bindings: Optional[Mapping[str, object]] = None,
    stats: Optional[Mapping[str, object]] = None,
) -> EventEnvelope:
    payload: Dict[str, object] = {
        'scope': scope_name,
    }
    if bindings is not None:
        payload['bindings'] = list(bindings.keys())
    if stats is not None:
        payload['stats'] = dict(stats)
    return build_event(
        name,
        payload=payload,
        context=context,
        tags=('di', 'scope'),
    )


def optional_event(
    name: str,
    *,
    package: str,
    spec: Optional[str],
    status: Optional[str],
    version: Optional[str],
    error: Optional[Exception],
    context: Mapping[str, object],
) -> EventEnvelope:
    payload: Dict[str, object] = {
        'package': package,
        'spec': spec,
        'status': status,
        'version': version,
    }
    if error is not None:
        payload['error'] = str(error)
        payload['error_type'] = type(error).__name__
        error_code = getattr(error, 'code', None)
        if error_code:
            payload['error_code'] = error_code
    severity = SEVERITY_ERROR if error is not None else SEVERITY_INFO
    return build_event(
        name,
        severity=severity,
        payload=payload,
        context=context,
        tags=('di', 'optional'),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _coerce_context_id(value: Optional[object]) -> Optional[str]:
    """Helper for normalizing context identifiers."""
    if value is None:
        return None
    text = value.strip() if isinstance(value, str) else str(value).strip()
    return text or None


# ============================================================================
# Module State
# ============================================================================

_correlation_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    'di_effect_correlation_id',
    default=None,
)
_run_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    'di_effect_run_id',
    default=None,
)
_scope_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    'di_effect_scope_id',
    default=None,
)
_trace_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    'di_effect_trace_id',
    default=None,
)
_span_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    'di_effect_span_id',
    default=None,
)
