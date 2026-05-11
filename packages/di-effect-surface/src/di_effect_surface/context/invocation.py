"""Shared invocation context helpers.

Responsibility: Normalize invocation identity and bind it into request scope and event context.
Usage: Use when adapting CLI, API, or web entrypoints into one canonical invocation contract.
Boundary: No transport-specific framework adapters.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import Any
from typing import Iterator
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_core.events.context import event_context
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.runtime.invocation._headers import coerce_header_value
from di_effect_core.runtime.invocation._headers import find_header_value
from di_effect_core.scope.builder import context_builder
from di_effect_stdlib.interop.headers import coerce_header_value
from di_effect_stdlib.interop.headers import find_header_value

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_INVOCATION_KEY = 'surface.invocation'
DEFAULT_REQUEST_ID_KEY = 'x-request-id'
DEFAULT_USER_ID_KEY = 'x-user-id'
DEFAULT_TRACE_ID_KEY = 'x-trace-id'

# ============================================================================
# Public API
# ============================================================================


@frozen
class InvocationContext:
    """Protocol-neutral invocation context."""

    request_id: Optional[str] = None
    user_id: Optional[str] = None
    trace_id: Optional[str] = None
    metadata: MapBackend[str, object] = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize identifiers after initialization."""
        if self.request_id is not None:
            request_id = normalize_non_empty_str(self.request_id, field='request_id')
            object.__setattr__(self, 'request_id', request_id)
        if self.user_id is not None:
            user_id = normalize_non_empty_str(self.user_id, field='user_id')
            object.__setattr__(self, 'user_id', user_id)
        if self.trace_id is not None:
            trace_id = normalize_non_empty_str(self.trace_id, field='trace_id')
            object.__setattr__(self, 'trace_id', trace_id)


def invocation_context_from_mapping(
    mapping: Optional[Mapping[object, Any]],
    *,
    request_id_key: str = DEFAULT_REQUEST_ID_KEY,
    user_id_key: str = DEFAULT_USER_ID_KEY,
    trace_id_key: str = DEFAULT_TRACE_ID_KEY,
    metadata: Optional[Mapping[str, object]] = None,
) -> InvocationContext:
    """Build an InvocationContext from a case-insensitive mapping."""
    request_id = coerce_header_value(
        find_header_value(mapping, request_id_key),
        field='request_id',
    )
    user_id = coerce_header_value(
        find_header_value(mapping, user_id_key),
        field='user_id',
    )
    trace_id = coerce_header_value(
        find_header_value(mapping, trace_id_key),
        field='trace_id',
    )
    return InvocationContext(
        request_id=request_id,
        user_id=user_id,
        trace_id=trace_id,
        metadata=pmap(metadata or {}),
    )


@contextmanager
def invocation_context_scope(
    context: Optional[InvocationContext] = None,
    *,
    key: str = DEFAULT_INVOCATION_KEY,
    alias_keys: Optional[Sequence[str]] = None,
    bindings: Optional[Mapping[str, object]] = None,
) -> Iterator[Optional[InvocationContext]]:
    """Enter an invocation scope and mirror core trace/correlation context."""
    merged = dict(bindings or {})
    for alias_key in _normalize_alias_keys(alias_keys):
        if context is not None:
            merged[alias_key] = context
    builder = context_builder(key, merged)
    if context is None:
        with builder.scope():
            yield None
        return
    with event_context(
        correlation_id=context.request_id,
        trace_id=context.trace_id,
    ), builder.scope(context):
        yield context


def get_invocation_context(key: str = DEFAULT_INVOCATION_KEY) -> Optional[InvocationContext]:
    """Return the current InvocationContext from the request scope."""
    return context_builder(key).get()


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_alias_keys(alias_keys: Optional[Sequence[str]]) -> Tuple[str, ...]:
    """Normalize alias keys passed to invocation_context_scope.

    Args:
        alias_keys (Optional[Sequence[str]]): Alias keys requested for the same context binding.

    Returns:
        Tuple[str, ...]: Normalized alias keys in declaration order.
    """
    if alias_keys is None:
        return ()
    return tuple(normalize_non_empty_str(alias_key, field='alias_key') for alias_key in alias_keys)
