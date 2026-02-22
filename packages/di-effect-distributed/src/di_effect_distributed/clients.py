"""Distributed compute helpers for Dask and Ray.

Responsibility: Adapt distributed compute helpers for Dask and Ray.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import Any
from typing import Callable
from typing import Iterator
from typing import Mapping
from typing import Optional

from di_effect_core.keys.core import NameKey
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Dependency Guard
# ============================================================================

_DASK = optional('dask', import_path='dask.distributed')
_RAY = optional('ray')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_DISTRIBUTED_KEY',
    'create_dask_client',
    'dask_client_scope',
    'init_ray',
    'shutdown_ray',
    'ray_runtime_scope',
    'get_distributed_client',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_DISTRIBUTED_KEY = 'distributed.client'

# ============================================================================
# Public API
# ============================================================================


def create_dask_client(
    scheduler_address: Optional[str] = None,
    *,
    dask_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a Dask distributed Client."""
    module = dask_module or _DASK.require('dask_distributed')
    client_factory = getattr(module, 'Client', None)
    client_factory = require_callable(
        client_factory, message='dask.distributed Client factory not found'
    )
    if scheduler_address:
        return client_factory(scheduler_address, **kwargs)
    return client_factory(**kwargs)


@contextmanager
def dask_client_scope(
    scheduler_address: Optional[str] = None,
    *,
    key: str = DEFAULT_DISTRIBUTED_KEY,
    bindings: Optional[Mapping[str, object]] = None,
    close: Optional[Callable[[Any], Any]] = None,
    dask_module: Optional[object] = None,
    **kwargs: Any,
) -> Iterator[Any]:
    """Create and bind a Dask client to the request scope."""
    client = create_dask_client(
        scheduler_address,
        dask_module=dask_module,
        **kwargs,
    )
    merged = dict(bindings or {})
    merged[key] = client
    with ScopeManager.enter_scope(**merged):
        try:
            yield client
        finally:
            _close_client(client, close)


def init_ray(
    address: Optional[str] = None,
    *,
    ray_module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Initialize a Ray runtime."""
    module = ray_module or _RAY.require('ray')
    initializer = getattr(module, 'init', None)
    initializer = require_callable(initializer, message='ray init function not found')
    if address:
        kwargs = dict(kwargs)
        kwargs.setdefault('address', address)
    return initializer(**kwargs)


def shutdown_ray(ray_module: Optional[object] = None) -> None:
    """Shutdown the Ray runtime when available."""
    module = ray_module or _RAY.require('ray')
    shutdown = getattr(module, 'shutdown', None)
    if callable(shutdown):
        shutdown()


@contextmanager
def ray_runtime_scope(
    address: Optional[str] = None,
    *,
    ray_module: Optional[object] = None,
    **kwargs: Any,
) -> Iterator[Any]:
    """Initialize Ray and ensure shutdown on exit."""
    result = init_ray(address=address, ray_module=ray_module, **kwargs)
    try:
        yield result
    finally:
        shutdown_ray(ray_module=ray_module)


def get_distributed_client(key: str = DEFAULT_DISTRIBUTED_KEY) -> Optional[Any]:
    """Return the current distributed client from the request scope."""
    return ScopeManager.get_request_instance(NameKey(key))


# ============================================================================
# Private Helpers
# ============================================================================


def _close_client(client: Any, close: Optional[Callable[[Any], Any]]) -> None:
    """Close client."""
    if close is not None:
        close(client)
        return
    closer = getattr(client, 'close', None)
    if callable(closer):
        closer()
