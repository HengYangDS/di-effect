"""Event context helpers.

Responsibility: Manage event context bindings so lifecycles stay predictable.
Usage: Use to bind correlation and scope identifiers.
Boundary: No event construction.
"""

# ============================================================================
# Imports
# ============================================================================

import contextvars
import uuid
from contextlib import contextmanager
from typing import Any
from typing import Dict
from typing import Iterator
from typing import Mapping
from typing import Optional
from typing import cast

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'current_event_context',
    'event_context',
    'event_context_map',
    'new_scope_id',
]

# ============================================================================
# Public API
# ============================================================================


def new_scope_id() -> str:
    """Generate a new scope identifier.

    Returns:
        str: New scope identifier.
    """
    return uuid.uuid4().hex


@contextmanager
def event_context(
    *,
    correlation_id: Optional[object] = None,
    run_id: Optional[object] = None,
    scope_id: Optional[object] = None,
    trace_id: Optional[object] = None,
    span_id: Optional[object] = None,
) -> Iterator[None]:
    """Bind event context values for emitted envelopes.

    Args:
        correlation_id (Optional[object]): Correlation identifier to bind.
        run_id (Optional[object]): Run identifier to bind.
        scope_id (Optional[object]): Scope identifier to bind.
        trace_id (Optional[object]): Trace identifier to bind.
        span_id (Optional[object]): Span identifier to bind.

    Yields:
        None: Context manager scope with bound event identifiers.
    """
    tokens = []
    if correlation_id is not None:
        tokens.append(
            (_correlation_id, cast(Any, _correlation_id).set(_coerce_context_id(correlation_id)))
        )
    if run_id is not None:
        tokens.append((_run_id, cast(Any, _run_id).set(_coerce_context_id(run_id))))
    if scope_id is not None:
        tokens.append((_scope_id, cast(Any, _scope_id).set(_coerce_context_id(scope_id))))
    if trace_id is not None:
        tokens.append((_trace_id, cast(Any, _trace_id).set(_coerce_context_id(trace_id))))
    if span_id is not None:
        tokens.append((_span_id, cast(Any, _span_id).set(_coerce_context_id(span_id))))
    try:
        yield
    finally:
        for var, token in reversed(tokens):
            var.reset(token)


def current_event_context() -> Dict[str, object]:
    """Return the currently bound event context values.

    Returns:
        Dict[str, object]: Mapping of context keys to values currently bound.
    """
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
    """Return a mutable event context with current bindings merged.

    Args:
        context (Optional[Mapping[str, object]]): Optional base mapping to merge into.

    Returns:
        Dict[str, object]: Mutable dictionary including current event bindings.
    """
    current = current_event_context()
    if context is None:
        return current
    if isinstance(context, dict):
        context_map = cast(Dict[str, object], context)
        for key, value in current.items():
            context_map.setdefault(key, value)
        return context_map
    current.update(context)
    return current


# ============================================================================
# Private Helpers
# ============================================================================


def _coerce_context_id(value: Optional[object]) -> Optional[str]:
    """Helper for normalizing context identifiers.

    Args:
        value (Optional[object]): Candidate context identifier.

    Returns:
        Optional[str]: Normalized context identifier.
    """
    if value is None:
        return None
    text = value.strip() if isinstance(value, str) else str(value).strip()
    return text or None


# ============================================================================
# Module State
# ============================================================================

_correlation_id = contextvars.ContextVar('di_effect_correlation_id', default=None)  # type: contextvars.ContextVar[Optional[str]]
_run_id = contextvars.ContextVar('di_effect_run_id', default=None)  # type: contextvars.ContextVar[Optional[str]]
_scope_id = contextvars.ContextVar('di_effect_scope_id', default=None)  # type: contextvars.ContextVar[Optional[str]]
_trace_id = contextvars.ContextVar('di_effect_trace_id', default=None)  # type: contextvars.ContextVar[Optional[str]]
_span_id = contextvars.ContextVar('di_effect_span_id', default=None)  # type: contextvars.ContextVar[Optional[str]]
