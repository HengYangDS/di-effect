"""Resolution operations for injector engine.

Responsibility: Implement core resolution steps so dependency lifecycles are uniform.
Usage: Use within injector resolution pipeline.
Boundary: No configuration or registration logic.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import TYPE_CHECKING
from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_compat.map_backend import MapBackend
from di_effect_core.events.payloads import dependency_event
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.exceptions.cycle import DependencyCycleError
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.config import ResolutionMetrics
from di_effect_core.injector.resolution import _resolution_stack
from di_effect_core.injector.resolution import _resolve_lazy
from di_effect_core.injector.resolve_ops.factory import create_instance
from di_effect_core.injector.scopes import _is_cached
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.registry.registration import Registration
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.runtime.lazy import make_lazy
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve',
    'resolve_with_metrics',
    'resolve_all',
    'resolve_dependency',
    'make_lazy_instance',
    'resolve_precompiled',
    'resolve_registered',
]

# ============================================================================
# Types and Constants
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.protocols import InjectorContext

_RESOLVE_HOOK_EXCEPTIONS = (
    AttributeError,
    ContractError,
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


def resolve(injector: 'InjectorContext', dep_key: DepKey) -> Any:
    """Resolve a dependency key through the registry and scopes.

    Args:
        injector (InjectorContext): Injector providing registry, scopes, and graph context.
        dep_key (DepKey): Dependency key to resolve.

    Returns:
        Any: Resolved dependency instance.

    Raises:
        DependencyCycleError: If the key is already in the resolution stack.
        DependencyNotFoundError: If the key is not registered.

    Examples:
        >>> instance = resolve(injector, dep_key)
    """
    key = normalize_dep_key(dep_key)
    key = injector._registry.resolve_alias(key)
    stack = _resolution_stack.get()

    # O(1) cycle detection using set (imported from resolution module)
    from di_effect_core.injector.resolution import _resolution_set

    resolution_set = _resolution_set.get()

    if key in resolution_set:
        raise DependencyCycleError(
            [*list(stack), key],
            entrypoint=key,
            registry_version=injector._version,
            scope=current_scope_name(),
            path=[*list(stack), key],
        )

    reg = injector._registry.get(key, resolve_alias=False)
    if reg is None:
        raise DependencyNotFoundError(
            key,
            list(stack),
            injector._registry.all_keys(),
            injector._registry.get_global_version(),
            current_scope_name(),
        )
    return resolve_registered(injector, key, reg, stack=stack)


def resolve_with_metrics(
    injector: 'InjectorContext',
    dep_key: DepKey,
) -> Tuple[Any, ResolutionMetrics]:
    """Resolve a dependency and return resolution metrics.

    Args:
        injector (InjectorContext): Injector providing registry and scope context.
        dep_key (DepKey): Dependency key to resolve.

    Returns:
        Tuple[Any, ResolutionMetrics]: Tuple of (instance, ResolutionMetrics).

    Examples:
        >>> instance, metrics = resolve_with_metrics(injector, dep_key)
    """
    key = normalize_dep_key(dep_key)
    key = injector._registry.resolve_alias(key)
    start = time.perf_counter()

    cached_before = _is_cached(
        injector._scope,
        key,
        injector._registry.get(key, resolve_alias=False),
    )

    from di_effect_core.injector.resolution import _resolution_max_depth

    depth_token = _resolution_max_depth.set(0)
    try:
        instance = resolve(injector, key)
        max_depth = _resolution_max_depth.get()
    finally:
        _resolution_max_depth.reset(depth_token)

    cached_after = _is_cached(
        injector._scope,
        key,
        injector._registry.get(key, resolve_alias=False),
    )

    duration_ms = (time.perf_counter() - start) * 1000
    hits = 1 if cached_before or cached_after else 0
    misses = 0 if hits else 1

    # Get current resolution state for observability
    graph_size = len(injector._graph._nodes)  # pylint: disable=protected-access

    # Calculate cache pressure (singleton cache utilization)
    singleton_count = len(injector._scope._singletons)  # pylint: disable=protected-access
    max_singletons = injector._config.limits.max_singletons
    cache_pressure = singleton_count / max_singletons if max_singletons else 0.0

    metrics = ResolutionMetrics(
        resolution_time_ms=duration_ms,
        cache_hits=hits,
        cache_misses=misses,
        dependencies_resolved=1,
        compilation_time_ms=0.0,
        max_stack_depth=max_depth,
        graph_size=graph_size,
        cache_pressure=cache_pressure,
        singleton_count=singleton_count,
        max_singletons=max_singletons,
    )
    return instance, metrics


def resolve_all(
    injector: 'InjectorContext',
    dep: Union[Mapping[str, Any], MapBackend[str, Any]],
    overrides: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Resolve a mapping of dependencies with overrides.

    Args:
        injector (InjectorContext): Injector providing resolution behavior.
        dep (Union[Mapping[str, Any], MapBackend[str, Any]]): Mapping of dependency names to dependency types.
        overrides (Optional[Mapping[str, Any]]): Explicit dependency values by name.

    Returns:
        Dict[str, Any]: Dict of resolved dependencies merged with overrides.

    Examples:
        >>> resolved = resolve_all(injector, computation.dep, overrides={})
    """
    overrides = dict(overrides or {})
    resolved = {}
    for name, dep_type in dep.items():
        if name in overrides:
            resolved[name] = overrides[name]
            continue
        resolved[name] = resolve_dependency(injector, dep_type)
    resolved.update(overrides)
    return resolved


def resolve_dependency(injector: 'InjectorContext', dep_type: Any) -> Any:
    """Resolve a dependency from a type or key marker.

    Args:
        injector (InjectorContext): Injector providing registry and scope context.
        dep_type (Any): Dependency descriptor or type.

    Returns:
        Any: Resolved dependency instance.

    Raises:
        TypeError: If the dependency descriptor is unsupported.

    Examples:
        >>> instance = resolve_dependency(injector, Service)
    """
    lazy_dep = lazy_target(dep_type)
    if lazy_dep is not None:
        target_key = normalize_dep_key(lazy_dep)
        target_key = injector._registry.resolve_alias(target_key)
        return make_lazy_instance(injector, target_key)

    if isinstance(dep_type, (TypeKey, NameKey)):
        return resolve(injector, dep_type)

    if isinstance(dep_type, type):
        return resolve(injector, TypeKey(dep_type))

    raise TypeError(f'Unsupported dependency type: {dep_type}')


def make_lazy_instance(injector: 'InjectorContext', dep_key: DepKey) -> Any:
    """Create a lazy resolver for a dependency.

    Args:
        injector (InjectorContext): Injector providing resolution behavior.
        dep_key (DepKey): Dependency key to resolve lazily.

    Returns:
        Any: Lazy wrapper for deferred resolution.

    Examples:
        >>> lazy_dep = make_lazy_instance(injector, dep_key)
    """
    return make_lazy(
        dep_key,
        lambda: _resolve_lazy(injector, dep_key),
    )


def resolve_precompiled(
    injector: 'InjectorContext',
    key: DepKey,
    reg: Registration,
) -> Any:
    """Resolve a dependency using a precompiled registration.

    Args:
        injector (InjectorContext): Injector providing registry and scope context.
        key (DepKey): Dependency key to resolve.
        reg (Registration): Registration to use for resolution.

    Returns:
        Any: Resolved dependency instance.

    Raises:
        DependencyCycleError: If the key is already in the resolution stack.

    Examples:
        >>> instance = resolve_precompiled(injector, key, reg)
    """
    stack = _resolution_stack.get()
    if key in stack:
        raise DependencyCycleError(
            [*list(stack), key],
            entrypoint=key,
            registry_version=injector._version,
            scope=current_scope_name(),
            path=[*list(stack), key],
        )
    return resolve_registered(injector, key, reg, stack=stack)


def resolve_registered(
    injector: 'InjectorContext',
    key: DepKey,
    reg: Registration,
    *,
    stack: Tuple[DepKey, ...],
) -> Any:
    """Resolve a dependency from a registry entry.

    Args:
        injector (InjectorContext): Injector providing scopes and cache policies.
        key (DepKey): Dependency key to resolve.
        reg (Registration): Registration metadata for resolution.
        stack (Tuple[DepKey, ...]): Current resolution stack for cycle detection.

    Returns:
        Any: Resolved dependency instance.

    Raises:
        ResolutionDepthExceededError: If stack depth exceeds the configured limit.
        _RESOLVE_HOOK_EXCEPTIONS: Raised when the operation fails.

    Examples:
        >>> instance = resolve_registered(injector, key, reg, stack=())
    """
    from di_effect_core.exceptions.resource import ResolutionDepthExceededError

    # Check resolution depth before proceeding
    stack_depth = len(stack) + 1
    max_depth = injector._config.limits.max_resolution_depth
    if max_depth is not None and stack_depth > max_depth:
        resolution_path = [key_display(k) for k in (*stack, key)]
        raise ResolutionDepthExceededError(
            depth=stack_depth,
            limit=max_depth,
            resolution_path=resolution_path,
        )

    # Update both stack (for ordering) and set (for O(1) lookup)
    from di_effect_core.injector.resolution import _resolution_set

    token = _resolution_stack.set((*stack, key))
    resolution_set = _resolution_set.get()
    set_token = _resolution_set.set(resolution_set | {key})
    from di_effect_core.injector.resolution import _resolution_max_depth

    max_depth = _resolution_max_depth.get()
    if stack_depth > max_depth:
        _resolution_max_depth.set(stack_depth)

    try:
        if not injector._hooks.has_listeners():
            return injector._scope.get_instance(
                key,
                reg,
                lambda: create_instance(injector, key, reg),
            )

        path = [key_display(item) for item in [*list(stack), key]]
        context = build_hook_context(
            injector._version,
            injector._graph_version,
            path,
            reg.scope.value,
            backend_info=injector._map_backend_info,
        )
        injector._hooks.emit_event(
            dependency_event(
                'di.resolve.start',
                key,
                reg.scope.value,
                context,
            )
        )
        start = time.perf_counter()
        try:
            instance = injector._scope.get_instance(
                key,
                reg,
                lambda: create_instance(injector, key, reg),
            )
        except _RESOLVE_HOOK_EXCEPTIONS as exc:
            injector._hooks.emit_event(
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
        injector._hooks.emit_event(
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
        _resolution_stack.reset(token)
        _resolution_set.reset(set_token)
