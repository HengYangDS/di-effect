"""Event envelope and helpers for observability hooks."""

import time
from typing import Any
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.patches import field
from di_effect_compat.patches import frozen
from di_effect_core.keys import key_display

SEVERITY_INFO = 'info'
SEVERITY_WARNING = 'warning'
SEVERITY_ERROR = 'error'


@frozen
class EventEnvelope:
    """Standard event envelope for hooks."""

    name: str
    timestamp: float
    severity: str = SEVERITY_INFO
    payload: Mapping[str, object] = field(factory=dict)
    context: Mapping[str, object] = field(factory=dict)
    tags: Tuple[str, ...] = field(factory=tuple)

    def to_dict(self) -> dict:
        return {
            'name': self.name,
            'timestamp': self.timestamp,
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
) -> EventEnvelope:
    """Build a normalized event envelope."""
    return EventEnvelope(
        name=name,
        timestamp=time.time() if timestamp is None else float(timestamp),
        severity=severity,
        payload=dict(payload or {}),
        context=context if context is not None else {},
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
    payload = {
        'dependency': key_display(dep_type),
        'scope': scope_name,
        'path': list(context.get('path', [])),
        'backend': context.get('backend.map'),
    }
    if duration_ms is not None:
        payload['duration_ms'] = duration_ms
    if error is not None:
        payload['error'] = str(error)
        payload['error_type'] = type(error).__name__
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
    payload = {
        'computation': _callable_label(computation),
    }
    if duration_ms is not None:
        payload['duration_ms'] = duration_ms
    return build_event(
        name,
        payload=payload,
        context=context,
        tags=('di', 'computation'),
    )


def scope_event(
    name: str,
    scope_name: str,
    context: Mapping[str, object],
    *,
    bindings: Optional[Mapping[str, object]] = None,
    stats: Optional[Mapping[str, object]] = None,
) -> EventEnvelope:
    payload = {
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
    payload = {
        'package': package,
        'spec': spec,
        'status': status,
        'version': version,
    }
    if error is not None:
        payload['error'] = str(error)
        payload['error_type'] = type(error).__name__
    severity = SEVERITY_ERROR if error is not None else SEVERITY_INFO
    return build_event(
        name,
        severity=severity,
        payload=payload,
        context=context,
        tags=('di', 'optional'),
    )


def _callable_label(value: Any) -> str:
    target = getattr(value, '_fn', value)
    name = getattr(target, '__name__', None)
    if isinstance(name, str) and name:
        return name
    return type(target).__name__


__all__ = [
    'EventEnvelope',
    'SEVERITY_ERROR',
    'SEVERITY_INFO',
    'SEVERITY_WARNING',
    'build_event',
    'computation_event',
    'dependency_event',
    'optional_event',
    'scope_event',
]
