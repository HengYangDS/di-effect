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

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_compat.map_backend import MapBackend as PMap
from di_effect_compat.map_backend import map_backend as pmap
from di_effect_core.events.context import event_context
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.runtime.invocation._headers import coerce_header_value
from di_effect_core.runtime.invocation._headers import find_header_value
from di_effect_core.scope.builder import context_builder

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_INVOCATION_KEY',
    'DEFAULT_REQUEST_ID_KEY',
    'DEFAULT_TRACE_ID_KEY',
    'DEFAULT_USER_ID_KEY',
    'InvocationContext',
    'get_invocation_context',
    'invocation_context_from_mapping',
    'invocation_context_scope',
]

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
    """Protocol-neutral invocation context.

    Attributes:
        request_id (Optional[str]): Request or correlation identifier when available.
        user_id (Optional[str]): User or actor identifier when available.
        trace_id (Optional[str]): Trace identifier when available.
        metadata (PMap[str, object]): Additional invocation metadata.
    """

    request_id: Optional[str] = None
    user_id: Optional[str] = None
    trace_id: Optional[str] = None
    metadata: PMap[str, object] = field(factory=pmap, converter=pmap)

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
    """Build an InvocationContext from a case-insensitive mapping.

    Args:
        mapping (Optional[Mapping[object, Any]]): Transport metadata or header mapping.
        request_id_key (str): Mapping key used to resolve request IDs.
        user_id_key (str): Mapping key used to resolve user IDs.
        trace_id_key (str): Mapping key used to resolve trace IDs.
        metadata (Optional[Mapping[str, object]]): Additional metadata stored on the context.

    Returns:
        InvocationContext: Normalized invocation context.
    """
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
    """Enter an invocation scope and mirror core trace/correlation context.

    Args:
        context (Optional[InvocationContext]): Invocation context to bind.
        key (str): Primary scope key.
        alias_keys (Optional[Sequence[str]]): Extra scope keys bound to the same context.
        bindings (Optional[Mapping[str, object]]): Additional bindings merged into the scope.

    Yields:
        InvocationContext: The bound context, or None when no context is active.
    """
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
    """Return the current InvocationContext from the request scope.

    Args:
        key (str): Scope binding key.

    Returns:
        Optional[InvocationContext]: Currently bound invocation context.
    """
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
