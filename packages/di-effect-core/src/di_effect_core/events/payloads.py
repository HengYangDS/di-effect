"""Event payload builders.

Responsibility: Build structured event payloads so outputs stay consistent.
Usage: Use when emitting hook events.
Boundary: No logging or transport backends.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_core.events.constants import SEVERITY_ERROR
from di_effect_core.events.constants import SEVERITY_INFO
from di_effect_core.events.envelope import EventEnvelope
from di_effect_core.events.envelope import build_event
from di_effect_core.events.labels import comp_label
from di_effect_core.events.labels import dep_label

# ============================================================================
# Public API
# ============================================================================


def dependency_event(
    name: str,
    dep_type: object,
    scope_name: str,
    context: Mapping[str, object],
    *,
    duration_ms: Optional[float] = None,
    error: Optional[BaseException] = None,
) -> EventEnvelope:
    """Build an event envelope for dependency resolution.

    Notes:
        Error presence raises severity to error and adds error metadata.
    """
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
    computation: object,
    context: Mapping[str, object],
    *,
    duration_ms: Optional[float] = None,
) -> EventEnvelope:
    """Build an event envelope for computation execution."""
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
    plan: object,
    context: Mapping[str, object],
    *,
    duration_ms: Optional[float] = None,
    error: Optional[BaseException] = None,
) -> EventEnvelope:
    """Build an event envelope for plan execution.

    Notes:
        Error presence raises severity to error and adds error metadata.
    """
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
    """Build an event envelope for plan cache changes."""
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
    """Build an event envelope for scope activity."""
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
    """Build an event envelope for optional dependency resolution.

    Notes:
        Error presence raises severity to error and adds error metadata.
    """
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
