"""Async injector implementation for dependency resolution.

Responsibility: Resolve dependencies and execute computations asynchronously so resolution stays consistent.
Usage: Use when awaiting effect execution in async runtimes.
Boundary: Not a sync injector; use sync variants when needed.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import contextvars
import time
from typing import Any
from typing import Awaitable
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union
from typing import cast

from di_effect_compat.contextlib import asynccontextmanager
from di_effect_compat.map_backend import MapBackend
from di_effect_core.computation.core import Computation
from di_effect_core.concurrency.asyncio import to_thread
from di_effect_core.events.context import event_context
from di_effect_core.events.context import new_scope_id
from di_effect_core.events.payloads import computation_event
from di_effect_core.events.payloads import dependency_event
from di_effect_core.events.payloads import scope_event
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.config import DIConfig
from di_effect_core.injector.core import Injector
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result
from di_effect_core.result.helpers import is_result_instance
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.runtime.lazy import make_lazy
from di_effect_core.runtime.wrapping import is_async_callable
from di_effect_core.scope._shared import _build_scope_stats
from di_effect_core.scope.manager import ScopeManager
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AsyncInjector',
]

# ============================================================================
# Types and Constants
# ============================================================================

_RESOLUTION_ERROR_TYPES = (
    AttributeError,
    ContractError,
    DependencyCycleError,
    DependencyNotFoundError,
    KeyError,
    LookupError,
    OSError,
    RuntimeError,
    TypeError,
    ValueError,
)

# ============================================================================
# Public API
# ============================================================================


class AsyncInjector(Injector):
    """Async injector with asyncio.gather resolution."""

    # Initialization
    def __init__(self, config: Optional[DIConfig] = None) -> None:
        super().__init__(config=config)
        self._scope = ScopeManager(self._registry.get_global_version(), lock=asyncio.Lock())

    # Registration
    def register(
        self,
        dep_key: Optional[DepKey] = None,
        factory: Optional[Any] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ):
        """Register a dependency in the async injector.

        Args:
            dep_key: Dependency key or type.
            factory: Factory callable for name-based registration.
            scope: Scope for the registration.
            override: Whether to override existing registration.
        Returns:
            Registration instance.
        Raises:
            TypeError: If a name-based key is provided without a factory.
        """
        if dep_key is not None and factory is None:
            key = normalize_dep_key(dep_key)
            if not isinstance(key, TypeKey):
                raise TypeError(
                    'AsyncInjector requires an explicit factory for name-based registration'
                )
        return super().register(dep_key, factory, scope=scope, override=override)

    # Resolution
    async def resolve(self, dep_key: DepKey) -> Any:
        """Resolve a dependency asynchronously.

        Args:
            dep_key: Dependency key or type to resolve.
        Returns:
            Resolved dependency instance.
        Raises:
            DependencyCycleError: If a dependency cycle is detected.
            DependencyNotFoundError: If the dependency is missing.
        """
        key = normalize_dep_key(dep_key)
        key = self._registry.resolve_alias(key)
        stack = _async_resolution_stack.get()

        if key in stack:
            raise DependencyCycleError(
                [*list(stack), key],
                entrypoint=key,
                registry_version=self._version,
                scope=current_scope_name(),
                path=[*list(stack), key],
            )

        token = _async_resolution_stack.set((*stack, key))
        try:
            reg = self._registry.get(key, resolve_alias=False)
            if reg is None:
                raise DependencyNotFoundError(
                    key,
                    list(stack),
                    self._registry.all_keys(),
                    self._registry.get_global_version(),
                    current_scope_name(),
                )

            if not self._hooks.has_listeners():
                return await self._scope.get_instance_async(
                    key,
                    reg,
                    lambda: self._call_factory(reg.factory),
                )

            path = [key_display(item) for item in [*list(stack), key]]
            context = build_hook_context(
                self._version,
                self._graph_version,
                path,
                reg.scope.value,
            )
            self._hooks.emit_event(
                dependency_event(
                    'di.resolve.start',
                    key,
                    reg.scope.value,
                    context,
                )
            )
            start = time.perf_counter()
            try:
                instance = await self._scope.get_instance_async(
                    key,
                    reg,
                    lambda: self._call_factory(reg.factory),
                )
            except _RESOLUTION_ERROR_TYPES as exc:
                self._hooks.emit_event(
                    dependency_event(
                        'di.resolve.error',
                        key,
                        reg.scope.value,
                        context,
                        error=exc,
                    )
                )
                raise
            duration_ms = (time.perf_counter() - start) * 1000
            self._hooks.emit_event(
                dependency_event(
                    'di.resolve.end',
                    key,
                    reg.scope.value,
                    context,
                    duration_ms=duration_ms,
                )
            )
            return instance
        finally:
            _async_resolution_stack.reset(token)

    async def resolve_all(  # type: ignore[override]
        self,
        dep: Union[Mapping[str, Any], MapBackend[str, Any]],
        overrides: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Resolve a dependency mapping asynchronously.

        Args:
            dep: Mapping of dependency names to types.
            overrides: Optional pre-resolved values.
        Returns:
            Dictionary of resolved dependency values.
        """
        overrides = dict(overrides or {})
        to_resolve = [(name, dep_type) for name, dep_type in dep.items() if name not in overrides]

        tasks = [self._resolve_dependency(dep_type) for _, dep_type in to_resolve]
        results = await asyncio.gather(*tasks)
        resolved = {name: result for (name, _), result in zip(to_resolve, results)}
        resolved.update(overrides)
        return resolved

    # Execution
    async def run(  # type: ignore[override]
        self,
        computation: Union[Computation, Callable[..., Any]],
        **overrides: Any,
    ) -> Result:
        """Run a computation asynchronously with dependency resolution.

        Args:
            computation: Computation or callable to execute.
            **overrides: Dependency overrides for the computation.
        Returns:
            Result produced by the computation.
        """
        prepared = self._prepare_computation(computation)

        resolved_dependencies = await self.resolve_all(prepared.dep, overrides)
        ctx = dict(resolved_dependencies)
        ctx.update(overrides)

        async def _execute() -> Result:
            if is_async_callable(prepared._fn):
                value = await cast(Awaitable[Any], prepared._fn(**ctx))
                if not is_result_instance(value):
                    raise ContractError('Computation must return Result')
                return value
            result = prepared.effect.run(ctx)
            if not is_result_instance(result):
                raise ContractError('Computation must return Result')
            return result

        return await self._run_with_hooks_async(prepared, _execute)

    # Scopes
    @asynccontextmanager
    async def scope(self, **bindings: Any):
        """Enter a request scope asynchronously.

        Args:
            **bindings: Dependency bindings for the scope.
        Yields:
            AsyncInjector bound to the scope.
        """
        async with _scope_context_async(
            self,
            scope_name='request',
            enter_scope=ScopeManager.enter_scope,
            bindings=bindings,
        ) as injector:
            yield injector

    @asynccontextmanager
    async def session_scope(self, **bindings: Any):
        """Enter a session scope asynchronously.

        Args:
            **bindings: Dependency bindings for the scope.
        Yields:
            AsyncInjector bound to the scope.
        """
        async with _scope_context_async(
            self,
            scope_name='session',
            enter_scope=ScopeManager.enter_session,
            bindings=bindings,
        ) as injector:
            yield injector

    @asynccontextmanager
    async def tenant_scope(self, **bindings: Any):
        """Enter a tenant scope asynchronously (alias of session scope).

        Args:
            **bindings: Dependency bindings for the scope.
        Yields:
            AsyncInjector bound to the scope.
        """
        async with self.session_scope(**bindings) as injector:
            yield injector

    # Internal Helpers
    async def _call_factory(self, factory):
        """Internal helper for call factory."""
        if is_async_callable(factory):
            return await factory()
        return await to_thread(factory)

    async def _resolve_dependency(self, dep_type: Any) -> Any:
        """Resolve dependency."""
        lazy_dep = lazy_target(dep_type)
        if lazy_dep is not None:
            target_key = normalize_dep_key(lazy_dep)
            target_key = self._registry.resolve_alias(target_key)
            return make_lazy(
                target_key,
                lambda: _resolve_lazy_async(self, target_key),
                is_async=True,
            )

        if isinstance(dep_type, (TypeKey, NameKey)):
            return await self.resolve(dep_type)

        if isinstance(dep_type, type):
            return await self.resolve(TypeKey(dep_type))

        raise TypeError(f'Unsupported dependency type: {dep_type}')

    async def _run_with_hooks_async(
        self,
        computation: Computation,
        runner: Callable[[], Awaitable[Result]],
    ) -> Result:
        """Internal helper for run with hooks async."""
        if not self._hooks.has_listeners():
            return await runner()
        hook_context = build_hook_context(
            self._version,
            self._graph_version,
            [],
            current_scope_name(),
        )
        self._hooks.emit_event(
            computation_event(
                'di.computation.start',
                computation,
                hook_context,
            )
        )
        start = time.perf_counter()
        result = await runner()
        duration_ms = (time.perf_counter() - start) * 1000
        self._hooks.emit_event(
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


async def _resolve_lazy_async(injector: AsyncInjector, target_key: DepKey) -> Any:
    """Resolve lazy async."""
    stack = _async_resolution_stack.get()
    if target_key in stack:
        raise DependencyCycleError(
            [*list(stack), target_key],
            entrypoint=target_key,
            registry_version=injector._version,
            scope=current_scope_name(),
            path=[*list(stack), target_key],
            lazy=True,
        )
    return await injector.resolve(target_key)


@asynccontextmanager
async def _scope_context_async(
    injector: AsyncInjector,
    *,
    scope_name: str,
    enter_scope: Any,
    bindings: Mapping[str, Any],
):
    """Internal helper for scope context async."""
    scope_id = new_scope_id()
    with event_context(scope_id=scope_id):
        context = build_hook_context(
            injector._version,
            injector._graph_version,
            [],
            scope_name,
        )
        injector._hooks.emit_event(
            scope_event(
                'di.scope.enter',
                scope_name,
                context,
                bindings=bindings,
            )
        )
        start = time.perf_counter()
        with enter_scope(**bindings) as scope_context:
            try:
                yield injector
            finally:
                stats = _build_scope_stats(scope_context, start_time=start, bindings=bindings)
                injector._hooks.emit_event(
                    scope_event(
                        'di.scope.exit',
                        scope_name,
                        context,
                        stats=stats,
                    )
                )


# ============================================================================
# Module State
# ============================================================================

_async_resolution_stack: contextvars.ContextVar[Tuple[DepKey, ...]] = contextvars.ContextVar(
    '_async_resolution_stack', default=()
)
