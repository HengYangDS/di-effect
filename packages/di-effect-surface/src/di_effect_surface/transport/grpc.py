"""gRPC transport helpers for the shared invocation surface.

Responsibility: Adapt gRPC metadata and channels onto the canonical invocation surface.
Usage: Use when binding gRPC calls into di-effect request scope or opening channels.
Boundary: No orchestration or lifecycle management beyond transport adaptation.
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
from typing import cast

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable
from di_effect_surface.context.invocation import InvocationContext
from di_effect_surface.context.invocation import invocation_context_from_mapping
from di_effect_surface.context.invocation import invocation_context_scope
from di_effect_surface.transport.dependencies import require_transport_dependency
from di_effect_surface.transport.dependencies import transport_optional_dependency
from di_effect_surface.transport.registry import TRANSPORT_GRPC

# ============================================================================
# Types and Constants
# ============================================================================

_GRPC = transport_optional_dependency(TRANSPORT_GRPC)
DEFAULT_GRPC_CONTEXT_KEY = 'grpc.context'
METADATA_PAIR_SIZE = 2

# ============================================================================
# Public API
# ============================================================================


@frozen
class GrpcContext:
    """Captured gRPC request context."""

    invocation: InvocationContext = field(factory=InvocationContext)
    method: Optional[str] = None
    peer: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        """Normalize fields after initialization."""
        if not isinstance(self.invocation, InvocationContext):
            raise TypeError('invocation must be an InvocationContext')
        if self.method is not None:
            object.__setattr__(
                self,
                'method',
                normalize_non_empty_str(self.method, field='method'),
            )
        if self.peer is not None:
            object.__setattr__(
                self,
                'peer',
                normalize_non_empty_str(self.peer, field='peer'),
            )

    @property
    def metadata(self) -> Mapping[str, str]:
        """Return normalized invocation metadata as a plain string mapping."""
        return {str(key): str(value) for key, value in self.invocation.metadata.items()}


def grpc_context_from_call(call: object) -> GrpcContext:
    """Extract gRPC context details from a call object."""
    method = _maybe_call(getattr(call, 'method', None))
    peer = _maybe_call(getattr(call, 'peer', None))
    metadata = _as_metadata(_maybe_call(getattr(call, 'invocation_metadata', None)))
    invocation = invocation_context_from_mapping(
        cast(Mapping[object, Any], metadata),
        metadata=metadata,
    )
    return GrpcContext(
        invocation=invocation, method=_as_optional_str(method), peer=_as_optional_str(peer)
    )


@contextmanager
def grpc_context_scope(
    call: object,
    *,
    key: str = DEFAULT_GRPC_CONTEXT_KEY,
    bindings: Optional[Mapping[str, object]] = None,
) -> Iterator[GrpcContext]:
    """Bind gRPC context into the request scope."""
    context = grpc_context_from_call(call)
    merged = dict(bindings or {})
    merged[key] = context
    with invocation_context_scope(context.invocation, bindings=merged):
        yield context


def create_grpc_channel(
    target: str,
    *,
    secure: bool = False,
    credentials: Optional[object] = None,
    grpc_module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Create a gRPC channel using optional grpcio."""
    module = grpc_module or _ensure_grpc()
    if secure:
        if credentials is None:
            raise ValueError('credentials required for secure channel')
        factory = require_callable(
            getattr(module, 'secure_channel', None),
            message='grpc secure_channel not callable',
        )
        return factory(target, credentials, **kwargs)
    factory = require_callable(
        getattr(module, 'insecure_channel', None),
        message='grpc insecure_channel not callable',
    )
    return factory(target, **kwargs)


# ============================================================================
# Private Helpers
# ============================================================================


def _as_metadata(value: object) -> Dict[str, str]:
    """Normalize metadata input into a string mapping."""
    if value is None:
        return {}
    if isinstance(value, Mapping):
        return {str(key): str(item) for key, item in value.items()}
    if isinstance(value, (str, bytes)):
        raise TypeError('metadata must be a mapping or iterable of pairs')
    if isinstance(value, Iterable):
        metadata: Dict[str, str] = {}
        for item in value:
            if not isinstance(item, (list, tuple)) or len(item) != METADATA_PAIR_SIZE:
                raise TypeError('metadata iterable items must be key/value pairs')
            key, metadata_value = item
            metadata[str(key)] = str(metadata_value)
        return metadata
    raise TypeError('metadata must be a mapping or iterable of pairs')


def _maybe_call(value: object) -> object:
    """Call a zero-argument callable or return the value unchanged."""
    if callable(value):
        call = require_callable(value, message='gRPC context accessor must be callable')
        return call()
    return value


def _ensure_grpc() -> object:
    """Resolve the optional gRPC dependency."""
    return require_transport_dependency(TRANSPORT_GRPC, feature='grpcio', label='grpcio')


def _as_optional_str(value: object) -> Optional[str]:
    """Return a string value when present."""
    if value is None:
        return None
    return str(value)
