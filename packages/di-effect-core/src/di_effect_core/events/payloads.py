"""Event payload builders.

Responsibility: Build structured event payloads so outputs stay consistent.
Usage: Use when emitting hook events.
Boundary: No logging or transport backends.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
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
# Exports
# ============================================================================

__all__ = [
    'computation_event',
    'dependency_event',
    'optional_event',
    'plan_cache_event',
    'plan_event',
    'scope_event',
]

# ============================================================================
# Public API
# ============================================================================


def dependency_event(
    name: str,
    dep_type: Any,
    scope_name: str,
    context: Mapping[str, object],
    *,
    duration_ms: Optional[float] = None,
    error: Optional[Exception] = None,
) -> EventEnvelope:
    """Build an event envelope for dependency resolution.

    Args:
        name: Event name.
        dep_type: Dependency type or key label source.
        scope_name: Active scope name.
        context: Base event context to merge.
        duration_ms: Optional duration in milliseconds.
        error: Optional exception to include in the payload.

    Returns:
        EventEnvelope for dependency activity.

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
    computation: Any,
    context: Mapping[str, object],
    *,
    duration_ms: Optional[float] = None,
) -> EventEnvelope:
    """Build an event envelope for computation execution.

    Args:
        name: Event name.
        computation: Computation or effect object.
        context: Base event context to merge.
        duration_ms: Optional duration in milliseconds.

    Returns:
        EventEnvelope for computation activity.
    """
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
    """Build an event envelope for plan execution.

    Args:
        name: Event name.
        plan: Execution plan instance or compatible object.
        context: Base event context to merge.
        duration_ms: Optional duration in milliseconds.
        error: Optional exception to include in the payload.

    Returns:
        EventEnvelope for plan activity.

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
    """Build an event envelope for plan cache changes.

    Args:
        name: Event name.
        context: Base event context to merge.
        removed: Count of removed entries.
        remaining: Count of remaining entries.
        mode: Cache policy or mode label.
        plan_ids: Optional list of plan identifiers.
        reason: Optional reason for the change.

    Returns:
        EventEnvelope for cache activity.
    """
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
    """Build an event envelope for scope activity.

    Args:
        name: Event name.
        scope_name: Scope name associated with the event.
        context: Base event context to merge.
        bindings: Optional mapping of bindings to include.
        stats: Optional scope statistics to include.

    Returns:
        EventEnvelope for scope activity.
    """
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

    Args:
        name: Event name.
        package: Package name being checked.
        spec: Optional requirement specifier.
        status: Optional status label.
        version: Optional resolved version.
        error: Optional exception to include in the payload.
        context: Base event context to merge.

    Returns:
        EventEnvelope for optional dependency activity.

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
