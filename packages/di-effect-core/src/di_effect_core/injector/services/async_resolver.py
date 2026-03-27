"""Async resolver helpers for injector composition.

Responsibility: Resolve dependencies asynchronously with hooks and scope caching.
Usage: Used by AsyncInjector to keep async resolution logic isolated.
Boundary: No registry mutation or plan execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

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

import di_effect_core.keys.core as keys
from di_effect_compat.map_backend import MapBackend
from di_effect_core.events.payloads import dependency_event
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.protocols import AsyncInjectorContext
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.runtime.lazy import make_lazy
from di_effect_core.runtime.wrapping import is_async_callable
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AsyncResolver',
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
_POST_INIT_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)
_EMPTY_ASYNC_RESOLUTION_STACK = cast(Tuple[keys.DepKey, ...], ())

# ============================================================================
# Public API
# ============================================================================


class AsyncResolver:
    """Async resolution helpers bound to an injector context."""

    def __init__(self, ctx: AsyncInjectorContext) -> None:
        """Initialize the async resolver.

        Args:
            ctx (AsyncInjectorContext): Async injector context.
        """
        self._ctx = ctx

    async def resolve(self, dep_key: keys.DepKey) -> Any:
        """Resolve a dependency asynchronously.

        Args:
            dep_key (keys.DepKey): Dependency key or type to resolve.

        Returns:
            Any: Resolved dependency instance.

        Raises:
            DependencyCycleError: If a dependency cycle is detected.
            ResolutionDepthExceededError: If resolution exceeds max depth.
            DependencyNotFoundError: If the dependency is missing.
            _RESOLUTION_ERROR_TYPES: Raised when the operation fails.
        """
        key = normalize_dep_key(dep_key)
        key = self._ctx._registry.resolve_alias(key)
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
            from di_effect_core.exceptions.resource import ResolutionDepthExceededError

            resolution_path = [key_display(k) for k in (*stack, key)]
            raise ResolutionDepthExceededError(
                depth=len(stack) + 1,
                limit=max_depth,
                resolution_path=resolution_path,
            )

        token = _async_resolution_stack.set((*stack, key))
        set_token = _async_resolution_set.set(resolution_set | {key})
        try:
            reg = self._ctx._registry.get(key, resolve_alias=False)
            if reg is None:
                raise DependencyNotFoundError(
                    key,
                    list(stack),
                    self._ctx._registry.all_keys(),
                    self._ctx._registry.get_global_version(),
                    current_scope_name(),
                )

            if not self._ctx._hooks.has_listeners():
                return await self._ctx._scope.get_instance_async(
                    key,
                    reg,
                    lambda: self._call_factory(reg.factory),
                )

            path = [key_display(item) for item in [*list(stack), key]]
            context = build_hook_context(
                self._ctx._version,
                self._ctx._graph_version,
                path,
                reg.scope.value,
                backend_info=self._ctx._map_backend_info,
            )
            self._ctx._hooks.emit_event(
                dependency_event(
                    'di.resolve.start',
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
                        'di.resolve.error',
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
            _async_resolution_set.reset(set_token)

    async def resolve_all(
        self,
        dep: Union[Mapping[str, Any], MapBackend[str, Any]],
        overrides: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Resolve a dependency mapping asynchronously.

        Args:
            dep (Union[Mapping[str, Any], MapBackend[str, Any]]): Mapping of dependency names to types.
            overrides (Optional[Mapping[str, Any]]): Optional pre-resolved values.

        Returns:
            Dict[str, Any]: Dictionary of resolved dependency values.
        """
        overrides = dict(overrides or {})
        to_resolve = [(name, dep_type) for name, dep_type in dep.items() if name not in overrides]
        tasks = [self.resolve_dependency(dep_type) for _, dep_type in to_resolve]
        results = await _gather(*tasks)
        resolved = {name: result for (name, _), result in zip(to_resolve, results)}
        resolved.update(overrides)
        return resolved

    async def resolve_dependency(self, dep_type: Any) -> Any:
        """Resolve dependency descriptor asynchronously.

        Args:
            dep_type (Any): Input dep type.

        Returns:
            Any: Computed result.

        Raises:
            TypeError: Raised when the operation fails.
        """
        lazy_dep = lazy_target(dep_type)
        if lazy_dep is not None:
            target_key = normalize_dep_key(lazy_dep)
            target_key = self._ctx._registry.resolve_alias(target_key)
            lazy_key = target_key

            def _resolver(key: keys.DepKey = lazy_key) -> Awaitable[Any]:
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

        raise TypeError(f'Unsupported dependency type: {dep_type}')

    async def _call_factory(self, factory: Callable[[], Any]) -> Any:
        """Return call factory.

        Args:
            factory (Callable[[], Any]): Input factory.

        Returns:
            Any: Computed result.

        Raises:
            ContractError: Raised when the operation fails.
        """
        if is_async_callable(factory):
            instance = await factory()
        else:
            instance = await _to_thread(factory)
        if hasattr(instance, '__post_init__'):
            try:
                instance.__post_init__()
            except _POST_INIT_EXCEPTIONS as exc:
                raise ContractError(f'post_init failed: {exc}') from exc
        return instance


# ============================================================================
# Private Helpers
# ============================================================================


async def _resolve_lazy_async(
    injector: AsyncInjectorContext,
    target_key: keys.DepKey,
) -> Any:
    """Resolve lazy dependency asynchronously.

    Args:
        injector (AsyncInjectorContext): Input injector.
        target_key (keys.DepKey): Input target key.

    Returns:
        Any: Computed result.

    Raises:
        DependencyCycleError: Raised when the operation fails.
    """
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


async def _gather(*tasks: Awaitable[Any]) -> Any:
    """Gather awaitables using asyncio.gather.

    Args:
        *tasks (Awaitable[Any]): Input tasks.

    Returns:
        Any: Computed result.
    """
    import asyncio

    return await asyncio.gather(*tasks)


async def _to_thread(factory: Callable[[], Any]) -> Any:
    """Run a sync factory in a thread.

    Args:
        factory (Callable[[], Any]): Input factory.

    Returns:
        Any: Computed result.
    """
    from di_effect_core.concurrency.asyncio import to_thread

    return await to_thread(factory)


# ============================================================================
# Module State
# ============================================================================

_async_resolution_stack: contextvars.ContextVar[Tuple[keys.DepKey, ...]] = contextvars.ContextVar(
    '_async_resolution_stack',
    default=_EMPTY_ASYNC_RESOLUTION_STACK,
)

_async_resolution_set: contextvars.ContextVar[frozenset] = contextvars.ContextVar(
    '_async_resolution_set',
    default=frozenset(),
)
