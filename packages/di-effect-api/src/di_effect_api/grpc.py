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
from di_effect_core.scope.manager import ScopeManager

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
    """Captured gRPC request context."""

    method: Optional[str] = None
    peer: Optional[str] = None
    metadata: Mapping[str, str] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Normalize fields after initialization."""
        if self.method is not None:
            method = normalize_non_empty_str(self.method, field='method')
            object.__setattr__(self, 'method', method)
        if self.peer is not None:
            peer = normalize_non_empty_str(self.peer, field='peer')
            object.__setattr__(self, 'peer', peer)
        object.__setattr__(self, 'metadata', _as_metadata(self.metadata))


def grpc_context_from_call(call: Any) -> GrpcContext:
    """Extract gRPC context details from a call object."""
    method = _maybe_call(getattr(call, 'method', None))
    peer = _maybe_call(getattr(call, 'peer', None))
    metadata = _maybe_call(getattr(call, 'invocation_metadata', None))
    return GrpcContext(method=method, peer=peer, metadata=_as_metadata(metadata))


@contextmanager
def grpc_context_scope(
    call: Any,
    *,
    key: str = DEFAULT_GRPC_CONTEXT_KEY,
    bindings: Optional[Mapping[str, object]] = None,
) -> Iterator[GrpcContext]:
    """Bind gRPC context into the request scope."""
    context = grpc_context_from_call(call)
    merged = dict(bindings or {})
    merged[key] = context
    with ScopeManager.enter_scope(**merged):
        yield context


def create_grpc_channel(
    target: str,
    *,
    secure: bool = False,
    credentials: Optional[Any] = None,
    grpc_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a gRPC channel using optional grpcio."""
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
    """Return as metadata."""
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
    """Return maybe call."""
    if callable(value):
        return value()
    return value
