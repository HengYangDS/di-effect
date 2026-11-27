"""Distributed runtime client helpers for Dask and Ray.

Responsibility: Host optional distributed-runtime client helpers inside the canonical data package.
Usage: Import when data pipelines need Dask or Ray client/runtime bindings.
Boundary: No orchestration or scheduler semantics beyond client/runtime lifecycle helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Generator
from collections.abc import Mapping
from contextlib import contextmanager

from di_effect_core.keys.core import NameKey
from di_effect_core.optional.core import require_callable
from di_effect_core.scope.manager import ScopeManager
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_DASK
from di_effect_data.runtime.integrations.registry import DEPENDENCY_RAY

# ============================================================================
# Types and Constants
# ============================================================================

_DASK = data_runtime_optional_dependency(DEPENDENCY_DASK)
_RAY = data_runtime_optional_dependency(DEPENDENCY_RAY)
DEFAULT_DISTRIBUTED_KEY = "distributed.client"

# ============================================================================
# Public API
# ============================================================================


def create_dask_client(
    scheduler_address: str | None = None,
    *,
    dask_module: object | None = None,
    **kwargs: object,
) -> object:
    """Create a Dask distributed Client."""
    module = dask_module if dask_module is not None else _DASK.require("dask_distributed")
    client_factory = getattr(module, "Client", None)
    client_factory = require_callable(
        client_factory, message="dask.distributed Client factory not found"
    )
    if scheduler_address:
        return client_factory(scheduler_address, **kwargs)
    return client_factory(**kwargs)


@contextmanager
def dask_client_scope(
    scheduler_address: str | None = None,
    *,
    key: str = DEFAULT_DISTRIBUTED_KEY,
    bindings: Mapping[str, object] | None = None,
    close: Callable[[object], object] | None = None,
    dask_module: object | None = None,
    **kwargs: object,
) -> Generator[object, None, None]:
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
    address: str | None = None,
    *,
    ray_module: object | None = None,
    **kwargs: object,
) -> object:
    """Initialize a Ray runtime."""
    module = ray_module if ray_module is not None else _RAY.require("ray")
    initializer = getattr(module, "init", None)
    initializer = require_callable(initializer, message="ray init function not found")
    if address:
        kwargs = dict(kwargs)
        kwargs.setdefault("address", address)
    return initializer(**kwargs)


def shutdown_ray(ray_module: object | None = None) -> None:
    """Shutdown the Ray runtime when available."""
    module = ray_module if ray_module is not None else _RAY.require("ray")
    shutdown = getattr(module, "shutdown", None)
    if callable(shutdown):
        shutdown()


@contextmanager
def ray_runtime_scope(
    address: str | None = None,
    *,
    ray_module: object | None = None,
    **kwargs: object,
) -> Generator[object, None, None]:
    """Initialize Ray and ensure shutdown on exit."""
    result = init_ray(address=address, ray_module=ray_module, **kwargs)
    try:
        yield result
    finally:
        shutdown_ray(ray_module=ray_module)


def get_distributed_client(key: str = DEFAULT_DISTRIBUTED_KEY) -> object | None:
    """Return the current distributed client from the request scope."""
    return ScopeManager.get_request_instance(NameKey(key))


# ============================================================================
# Private Helpers
# ============================================================================


def _close_client(client: object, close: Callable[[object], object] | None) -> None:
    """Close client."""
    if close is not None:
        close(client)
        return
    closer = getattr(client, "close", None)
    if callable(closer):
        closer()
