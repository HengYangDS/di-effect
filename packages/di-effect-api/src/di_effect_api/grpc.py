"""GRPC integration helpers.

Responsibility: Adapt gRPC integration helpers.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import Any
from typing import Dict
from typing import Iterable
from typing import Iterator
from typing import Mapping
from typing import Optional

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable
from di_effect_core.runtime.invocation import InvocationContext
from di_effect_core.runtime.invocation import invocation_context_from_mapping
from di_effect_core.runtime.invocation import invocation_context_scope

# ============================================================================
# Dependency Guard
# ============================================================================

_GRPC = optional('grpcio', import_path='grpc')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_GRPC_CONTEXT_KEY',
    'GrpcContext',
    'create_grpc_channel',
    'grpc_context_from_call',
    'grpc_context_scope',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_GRPC_CONTEXT_KEY = 'grpc.context'

# ============================================================================
# Public API
# ============================================================================


@frozen
class GrpcContext:
    """Captured gRPC request context.

    Attributes:
        invocation (InvocationContext): Shared invocation contract extracted from metadata.
        method (Optional[str]): Normalized RPC method name when available.
        peer (Optional[str]): Normalized peer identifier when available.
    """

    invocation: InvocationContext = field(factory=InvocationContext)
    method: Optional[str] = None
    peer: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        """Normalize fields after initialization."""
        if not isinstance(self.invocation, InvocationContext):
            raise TypeError('invocation must be an InvocationContext')
        if self.method is not None:
            method = normalize_non_empty_str(self.method, field='method')
            object.__setattr__(self, 'method', method)
        if self.peer is not None:
            peer = normalize_non_empty_str(self.peer, field='peer')
            object.__setattr__(self, 'peer', peer)

    @property
    def metadata(self) -> Mapping[str, str]:
        """Return normalized invocation metadata as a plain string mapping."""
        return {str(key): str(value) for key, value in self.invocation.metadata.items()}


def grpc_context_from_call(call: Any) -> GrpcContext:
    """Extract gRPC context details from a call object.

    Args:
        call (Any): gRPC call-like object exposing metadata accessors.

    Returns:
        GrpcContext: Normalized request context snapshot.
    """
    method = _maybe_call(getattr(call, 'method', None))
    peer = _maybe_call(getattr(call, 'peer', None))
    metadata = _as_metadata(_maybe_call(getattr(call, 'invocation_metadata', None)))
    invocation = invocation_context_from_mapping(metadata, metadata=metadata)
    return GrpcContext(invocation=invocation, method=method, peer=peer)


@contextmanager
def grpc_context_scope(
    call: Any,
    *,
    key: str = DEFAULT_GRPC_CONTEXT_KEY,
    bindings: Optional[Mapping[str, object]] = None,
) -> Iterator[GrpcContext]:
    """Bind gRPC context into the request scope.

    Args:
        call (Any): gRPC call-like object used to derive context.
        key (str): Scope binding key for the captured context.
        bindings (Optional[Mapping[str, object]]): Optional extra scope bindings.

    Yields:
        GrpcContext: Captured context bound for the duration of the scope.
    """
    context = grpc_context_from_call(call)
    merged = dict(bindings or {})
    merged[key] = context
    with invocation_context_scope(context.invocation, bindings=merged):
        yield context


def create_grpc_channel(
    target: str,
    *,
    secure: bool = False,
    credentials: Optional[Any] = None,
    grpc_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a gRPC channel using optional grpcio.

    Args:
        target (str): Endpoint target passed to the gRPC channel factory.
        secure (bool): Whether to create a secure channel.
        credentials (Optional[Any]): Credentials required for secure channels.
        grpc_module (Optional[object]): Optional module override for testing.
        **kwargs (Any): Extra keyword arguments forwarded to the channel factory.

    Returns:
        Any: gRPC channel instance created by the selected factory.

    Raises:
        ValueError: If a secure channel is requested without credentials.
    """
    module = grpc_module or _GRPC.require('grpcio')
    if secure:
        if credentials is None:
            raise ValueError('credentials required for secure channel')
        factory = getattr(module, 'secure_channel', None)
        factory = require_callable(factory, message='grpc secure_channel not callable')
        return factory(target, credentials, **kwargs)
    factory = getattr(module, 'insecure_channel', None)
    factory = require_callable(factory, message='grpc insecure_channel not callable')
    return factory(target, **kwargs)


# ============================================================================
# Private Helpers
# ============================================================================


def _as_metadata(value: Any) -> Dict[str, str]:
    """Normalize metadata input into a string mapping.

    Args:
        value (Any): Mapping or iterable of key/value pairs to normalize.

    Returns:
        Dict[str, str]: Normalized metadata mapping.

    Raises:
        TypeError: If ``value`` is not a supported metadata container.
    """
    if value is None:
        return {}
    if isinstance(value, Mapping):
        return {str(k): str(v) for k, v in value.items()}
    if isinstance(value, (str, bytes)):
        raise TypeError('metadata must be a mapping or iterable of pairs')
    if isinstance(value, Iterable):
        return {str(k): str(v) for k, v in value}
    raise TypeError('metadata must be a mapping or iterable of pairs')


def _maybe_call(value: Any) -> Any:
    """Call one value when it is callable.

    Args:
        value (Any): Value or zero-argument callable.

    Returns:
        Any: Call result for callables, otherwise the original value.
    """
    if callable(value):
        return value()
    return value
