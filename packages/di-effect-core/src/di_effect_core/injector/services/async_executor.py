"""Async execution helpers for injector composition.

Responsibility: Execute computations asynchronously with hook emission.
Usage: Used by AsyncInjector to keep async execution logic isolated.
Boundary: No registry mutation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Awaitable
from typing import Callable
from typing import Mapping
from typing import Union
from typing import cast

import di_effect_core.injector.protocols as injector_protocols
from di_effect_core.computation.core import Computation
from di_effect_core.events.payloads import computation_event
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.result.base import Result
from di_effect_core.result.result_predicates import is_result_instance
from di_effect_core.runtime.wrapping import is_async_callable
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AsyncExecutor',
]

# ============================================================================
# Public API
# ============================================================================


class AsyncExecutor:
    """Async execution helpers bound to an injector context."""

    def __init__(
        self,
        ctx: injector_protocols.AsyncInjectorContext,
        resolver: injector_protocols.AsyncResolveOps,
    ) -> None:
        """Initialize the async executor.

        Args:
            ctx (injector_protocols.AsyncInjectorContext): Async injector context.
            resolver (injector_protocols.AsyncResolveOps): Async dependency resolver.
        """
        self._ctx = ctx
        self._resolver = resolver

    async def run(
        self,
        computation: Union[Computation, Callable[..., Any]],
        overrides: Mapping[str, Any],
    ) -> Result:
        """Run a computation asynchronously with dependency resolution.

        Args:
            computation (Union[Computation, Callable[..., Any]]): Computation or callable to run.
            overrides (Mapping[str, Any]): Dependency overrides by name.

        Returns:
            Result: Result produced by the computation.
        """
        prepared = self._ctx._executor.prepare_computation(computation)
        resolved_dependencies = await self._resolver.resolve_all(prepared.dep, overrides)
        ctx = dict(resolved_dependencies)
        ctx.update(overrides)

        async def _execute() -> Result:
            if is_async_callable(prepared._fn):
                value = await cast(Awaitable[Result], prepared._fn(**ctx))
                if not is_result_instance(value):
                    raise ContractError('Computation must return Result')
                return value
            result = prepared.effect.run(ctx)
            if not is_result_instance(result):
                raise ContractError('Computation must return Result')
            return result

        return await self._run_with_hooks_async(prepared, _execute)

    async def _run_with_hooks_async(
        self,
        computation: Computation,
        runner: Callable[[], Awaitable[Result]],
    ) -> Result:
        """Run a computation runner while emitting async hook events.

        Args:
            computation (Computation): Computation being executed.
            runner (Callable[[], Awaitable[Result]]): Async runner producing the result.

        Returns:
            Result: Result returned by the computation runner.
        """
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
                'di.computation.start',
                computation,
                hook_context,
            )
        )
        start = _perf_counter()
        result = await runner()
        duration_ms = (_perf_counter() - start) * 1000
        self._ctx._hooks.emit_event(
            computation_event(
                'di.computation.end',
                computation,
                hook_context,
                duration_ms=duration_ms,
            )
        )
        return result


# ============================================================================
# Private Helpers
# ============================================================================


def _perf_counter() -> float:
    """Return perf counter value.

    Returns:
        float: Monotonic performance-counter value.
    """
    import time

    return time.perf_counter()
