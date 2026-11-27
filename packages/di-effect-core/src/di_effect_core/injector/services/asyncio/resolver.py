"""Async resolver helpers for injector composition.

Responsibility: Resolve dependencies asynchronously with hooks and scope caching.
Usage: Used by AsyncInjector to keep async resolution logic isolated.
Boundary: No registry mutation or plan execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import contextvars
import time
from typing import TYPE_CHECKING
from typing import cast

from attrs import frozen

import di_effect_core.keys.core as keys
from di_effect_core.concurrency.asyncio import run_sync_callable
from di_effect_core.events.payloads import dependency_event
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.resolution.cycle import DependencyCycleError
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.exceptions.runtime.depth import ResolutionDepthExceededError
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.resolution import resolution_registry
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
_POST_INIT_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)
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

        max_depth = self._ctx._config.limits.max_resolution_depth
        if max_depth is not None and len(stack) + 1 > max_depth:
            resolution_path = [key_display(k) for k in (*stack, key)]
            raise ResolutionDepthExceededError(
                depth=len(stack) + 1,
                limit=max_depth,
                resolution_path=resolution_path,
            )

        token = _async_resolution_stack.set((*stack, key))
        set_token = _async_resolution_set.set(resolution_set | {key})
        try:
            reg = registry.get(key, resolve_alias=False)
            if reg is None:
                raise DependencyNotFoundError(
                    key,
                    list(stack),
                    registry.all_keys(),
                    self._ctx._version,
                    current_scope_name(),
                )

            if not self._ctx._hooks.has_listeners():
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
            self._ctx._hooks.emit_event(
                dependency_event(
                    "di.resolve.start",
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
            except _RESOLUTION_ERROR_TYPES as exc:
                self._ctx._hooks.emit_event(
                    dependency_event(
                        "di.resolve.error",
                        key,
                        reg.scope.value,
                        context,
                        error=exc,
                    )
                )
                raise
            duration_ms = (time.perf_counter() - start) * 1000
            self._ctx._hooks.emit_event(
                dependency_event(
                    "di.resolve.end",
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
        to_resolve = [(name, dep_type) for name, dep_type in dep.items() if name not in overrides]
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
            instance = await run_sync_callable(factory)
        post_init = getattr(instance, "__post_init__", None)
        if post_init is not None:
            post_init_callable = cast("Callable[[], object]", post_init)
            try:
                post_init_callable()
            except _POST_INIT_EXCEPTIONS as exc:
                raise ContractError(f"post_init failed: {exc}") from exc
        return instance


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


async def _gather(*tasks: Awaitable[object]) -> tuple[object, ...]:
    """Gather awaitables using asyncio.gather."""
    import asyncio

    return tuple(await asyncio.gather(*tasks))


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
