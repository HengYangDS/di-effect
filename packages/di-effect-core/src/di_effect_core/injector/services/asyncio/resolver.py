"""Async resolver helpers for injector composition.

Responsibility: Resolve dependencies asynchronously with hooks and scope caching.
Usage: Used by AsyncInjector to keep async resolution logic isolated.
Boundary: No registry mutation or plan execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import asyncio
import contextvars
import time
from typing import TYPE_CHECKING
from typing import cast

from attrs import frozen

import di_effect_core.keys.core as keys
from di_effect_core.computation.marker_contracts import dependency_items
from di_effect_core.events.names import RESOLVE_END
from di_effect_core.events.names import RESOLVE_ERROR
from di_effect_core.events.names import RESOLVE_START
from di_effect_core.events.payloads import dependency_event
from di_effect_core.exceptions.resolution.cycle import DependencyCycleError
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.resolution import check_resolution_depth
from di_effect_core.injector.resolution import report_unregistered
from di_effect_core.injector.resolution import resolution_registry
from di_effect_core.injector.resolve_ops.factory import post_initialized
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.runtime.lazy import make_lazy
from di_effect_core.runtime.wrapping import is_async_callable
from di_effect_core.scope.manager import current_scope_name

if TYPE_CHECKING:
    from collections.abc import Awaitable
    from collections.abc import Callable
    from collections.abc import Mapping

    from di_effect_core.injector.protocols import AsyncInjectorContext
    from di_effect_core.runtime.maps.backend import MapBackend

# ============================================================================
# Types and Constants
# ============================================================================

_EMPTY_ASYNC_RESOLUTION_STACK = cast("tuple[keys.DepKey, ...]", ())

# ============================================================================
# Public API
# ============================================================================


@frozen
class AsyncResolver:
    """Async resolution helpers bound to an injector context."""

    _ctx: AsyncInjectorContext

    async def resolve(self, dep_key: keys.DepKeyInput) -> object:
        """Resolve a dependency asynchronously."""
        registry = resolution_registry(self._ctx)
        key = normalize_dep_key(dep_key)
        key = registry.resolve_alias(key)
        stack = _async_resolution_stack.get()
        resolution_set = _async_resolution_set.get()

        if resolution_set:
            if key in resolution_set:
                raise DependencyCycleError(
                    [*list(stack), key],
                    entrypoint=key,
                    registry_version=self._ctx._version,
                    scope=current_scope_name(),
                    path=[*list(stack), key],
                )
        elif key in stack:
            raise DependencyCycleError(
                [*list(stack), key],
                entrypoint=key,
                registry_version=self._ctx._version,
                scope=current_scope_name(),
                path=[*list(stack), key],
            )

        check_resolution_depth(stack, key, self._ctx._config.limits.max_resolution_depth)

        token = _async_resolution_stack.set((*stack, key))
        set_token = _async_resolution_set.set(resolution_set | {key})
        try:
            reg = registry.get(key, resolve_alias=False)
            if reg is None:
                error = DependencyNotFoundError(
                    key,
                    list(stack),
                    registry.all_keys(),
                    self._ctx._version,
                    current_scope_name(),
                )
                report_unregistered(self._ctx, key, stack, error)
                raise error

            if not self._ctx.hooks.has_listeners():
                return await self._ctx._scope.get_instance_async(
                    key,
                    reg,
                    lambda: self._call_factory(reg.factory),
                )

            resolution_path = [key_display(item) for item in [*list(stack), key]]
            context = build_hook_context(
                self._ctx._version,
                self._ctx._graph_version,
                cast("list[object]", resolution_path),
                reg.scope.value,
                backend_info=self._ctx._map_backend_info,
            )
            self._ctx.hooks.emit_event(
                dependency_event(
                    RESOLVE_START,
                    key,
                    reg.scope.value,
                    context,
                )
            )
            start = time.perf_counter()
            try:
                instance = await self._ctx._scope.get_instance_async(
                    key,
                    reg,
                    lambda: self._call_factory(reg.factory),
                )
            except BaseException as exc:
                self._ctx.hooks.emit_event(
                    dependency_event(
                        RESOLVE_ERROR,
                        key,
                        reg.scope.value,
                        context,
                        error=exc,
                    )
                )
                raise
            duration_ms = (time.perf_counter() - start) * 1000
            self._ctx.hooks.emit_event(
                dependency_event(
                    RESOLVE_END,
                    key,
                    reg.scope.value,
                    context,
                    duration_ms=duration_ms,
                )
            )
            return instance
        finally:
            _async_resolution_stack.reset(token)
            _async_resolution_set.reset(set_token)

    async def resolve_all(
        self,
        dep: Mapping[str, object] | MapBackend,
        overrides: Mapping[str, object] | None = None,
    ) -> dict[str, object]:
        """Resolve a dependency mapping asynchronously."""
        overrides = dict(overrides or {})
        to_resolve = [
            (name, dep_type) for name, dep_type in dependency_items(dep) if name not in overrides
        ]
        tasks = [self.resolve_dependency(dep_type) for _, dep_type in to_resolve]
        results = await _gather(*tasks)
        resolved = {name: result for (name, _), result in zip(to_resolve, results, strict=False)}
        resolved.update(overrides)
        return resolved

    async def resolve_dependency(self, dep_type: object) -> object:
        """Resolve dependency descriptor asynchronously."""
        lazy_dep = lazy_target(dep_type)
        if lazy_dep is not None:
            target_key = normalize_dep_key(lazy_dep)
            registry = resolution_registry(self._ctx)
            target_key = registry.resolve_alias(target_key)
            lazy_key = target_key

            def _resolver(key: keys.DepKey = lazy_key) -> Awaitable[object]:
                return _resolve_lazy_async(self._ctx, key)

            return make_lazy(
                lazy_key,
                _resolver,
                is_async=True,
            )

        if isinstance(dep_type, (keys.TypeKey, keys.NameKey)):
            return await self.resolve(dep_type)

        if isinstance(dep_type, type):
            return await self.resolve(keys.TypeKey(dep_type))

        raise TypeError(f"Unsupported dependency type: {dep_type}")

    async def _call_factory(self, factory: Callable[[], object]) -> object:
        """Return call factory."""
        if is_async_callable(factory):
            async_factory = cast("Callable[[], Awaitable[object]]", factory)
            instance = await async_factory()
        else:
            instance = await asyncio.to_thread(factory)
        return post_initialized(instance)


# ============================================================================
# Private Helpers
# ============================================================================


async def _resolve_lazy_async(
    injector: AsyncInjectorContext,
    target_key: keys.DepKey,
) -> object:
    """Resolve lazy dependency asynchronously."""
    stack = _async_resolution_stack.get()
    resolution_set = _async_resolution_set.get()
    if resolution_set:
        if target_key in resolution_set:
            raise DependencyCycleError(
                [*list(stack), target_key],
                entrypoint=target_key,
                registry_version=injector._version,
                scope=current_scope_name(),
                path=[*list(stack), target_key],
                lazy=True,
            )
    elif target_key in stack:
        raise DependencyCycleError(
            [*list(stack), target_key],
            entrypoint=target_key,
            registry_version=injector._version,
            scope=current_scope_name(),
            path=[*list(stack), target_key],
            lazy=True,
        )
    return await injector.resolve(target_key)


async def _gather(*awaitables: Awaitable[object]) -> tuple[object, ...]:
    """Run the awaitables as tasks; at the first failure cancel the others and raise it."""
    tasks = [asyncio.ensure_future(awaitable) for awaitable in awaitables]
    if not tasks:
        return ()
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_EXCEPTION)
    finally:
        unfinished = [task for task in tasks if not task.done()]
        for task in unfinished:
            task.cancel()
        await asyncio.gather(*unfinished, return_exceptions=True)
        failures = [task.exception() for task in tasks if not task.cancelled()]
    for failure in failures:
        if failure is not None:
            raise failure
    return tuple(task.result() for task in tasks)


# ============================================================================
# Module State
# ============================================================================

_async_resolution_stack: contextvars.ContextVar[tuple[keys.DepKey, ...]] = contextvars.ContextVar(
    "_async_resolution_stack",
    default=_EMPTY_ASYNC_RESOLUTION_STACK,
)
_async_resolution_set: contextvars.ContextVar[frozenset[keys.DepKey]] = contextvars.ContextVar(
    "_async_resolution_set",
    default=frozenset(),
)
