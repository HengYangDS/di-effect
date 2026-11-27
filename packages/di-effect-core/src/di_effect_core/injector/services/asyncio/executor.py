"""Async execution helpers for injector composition.

Responsibility: Execute computations asynchronously with hook emission.
Usage: Used by AsyncInjector to keep async execution logic isolated.
Boundary: No registry mutation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Awaitable
from collections.abc import Callable
from collections.abc import Mapping
from time import perf_counter
from typing import Any
from typing import Protocol
from typing import cast

from attrs import frozen

from di_effect_core.computation.core import Computation
from di_effect_core.events.payloads import computation_event
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.protocols import AsyncInjectorContext
from di_effect_core.result.base import Result
from di_effect_core.result.predicates import is_result_instance
from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.wrapping import is_async_callable
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Definition Bindings
# ============================================================================


class _AsyncResolveOps(Protocol):
    """Protocol for async resolution helpers."""

    async def resolve_all(
        self,
        dep: Mapping[str, object] | MapBackend,
        overrides: Mapping[str, object] | None = None,
    ) -> dict[str, object]:
        """Resolve a mapping of dependencies asynchronously."""
        ...


# ============================================================================
# Public API
# ============================================================================


@frozen
class AsyncExecutor:
    """Async execution helpers bound to an injector context."""

    _ctx: AsyncInjectorContext
    _resolver: _AsyncResolveOps

    async def run(
        self,
        computation: Computation | Callable[..., Any],
        overrides: Mapping[str, Any],
    ) -> Result:
        """Run a computation asynchronously with dependency resolution."""
        prepared = self._ctx._executor.prepare_computation(computation)
        resolved_dependencies = await self._resolver.resolve_all(prepared.dep, overrides)
        ctx = dict(resolved_dependencies)
        ctx.update(overrides)

        async def _execute() -> Result:
            if is_async_callable(prepared._fn):
                value = await cast("Awaitable[Result]", prepared._fn(**ctx))
                if not is_result_instance(value):
                    raise ContractError("Computation must return Result")
                return value
            result = prepared.effect.run(ctx)
            if not is_result_instance(result):
                raise ContractError("Computation must return Result")
            return result

        return await self._run_with_hooks_async(prepared, _execute)

    async def _run_with_hooks_async(
        self,
        computation: Computation,
        runner: Callable[[], Awaitable[Result]],
    ) -> Result:
        """Run a computation runner while emitting async hook events."""
        if not self._ctx._hooks.has_listeners():
            return await runner()
        hook_context = build_hook_context(
            self._ctx._version,
            self._ctx._graph_version,
            [],
            current_scope_name(),
            backend_info=self._ctx._map_backend_info,
        )
        self._ctx._hooks.emit_event(
            computation_event(
                "di.computation.start",
                computation,
                hook_context,
            )
        )
        start = perf_counter()
        result = await runner()
        duration_ms = (perf_counter() - start) * 1000
        self._ctx._hooks.emit_event(
            computation_event(
                "di.computation.end",
                computation,
                hook_context,
                duration_ms=duration_ms,
            )
        )
        return result
