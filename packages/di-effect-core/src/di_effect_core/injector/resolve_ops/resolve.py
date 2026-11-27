"""Resolution operations for injector engine.

Responsibility: Implement core resolution steps so dependency lifecycles are uniform.
Usage: Use within injector resolution pipeline.
Boundary: No configuration or registration logic.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import time
from typing import TYPE_CHECKING
from typing import cast

from di_effect_core.events.payloads import dependency_event
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.exceptions.resolution.cycle import DependencyCycleError
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.exceptions.runtime.depth import ResolutionDepthExceededError
from di_effect_core.hooks.core import build_hook_context
from di_effect_core.injector.resolution import RESOLUTION_MAX_DEPTH_VAR
from di_effect_core.injector.resolution import RESOLUTION_SET_VAR
from di_effect_core.injector.resolution import RESOLUTION_STACK_VAR
from di_effect_core.injector.resolution import resolution_registry
from di_effect_core.injector.resolution import resolve_lazy
from di_effect_core.injector.resolution_metrics import ResolutionMetrics
from di_effect_core.injector.resolve_ops.factory import create_instance
from di_effect_core.injector.scopes import is_cached
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import DepKeyInput
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.runtime.lazy import lazy_target
from di_effect_core.runtime.lazy import make_lazy
from di_effect_core.scope.manager import current_scope_name

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from collections.abc import Mapping

    from di_effect_core.injector.protocols import InjectorContext
    from di_effect_core.registry.registration import Registration
    from di_effect_core.runtime.maps.backend import MapBackend

# ============================================================================
# Types and Constants
# ============================================================================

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


def resolve(injector: InjectorContext, dep_key: DepKeyInput) -> object:
    """Resolve a dependency key through the registry and scopes."""
    registry = resolution_registry(injector)
    key = normalize_dep_key(dep_key)
    key = registry.resolve_alias(key)
    stack = RESOLUTION_STACK_VAR.get()
    resolution_set = RESOLUTION_SET_VAR.get()

    if key in resolution_set:
        raise DependencyCycleError(
            [*list(stack), key],
            entrypoint=key,
            registry_version=injector._version,
            scope=current_scope_name(),
            path=[*list(stack), key],
        )

    reg = registry.get(key, resolve_alias=False)
    if reg is None:
        raise DependencyNotFoundError(
            key,
            list(stack),
            registry.all_keys(),
            injector._version,
            current_scope_name(),
        )
    return resolve_registered(injector, key, reg, stack=stack)


def resolve_with_metrics(
    injector: InjectorContext,
    dep_key: DepKeyInput,
) -> tuple[object, ResolutionMetrics]:
    """Resolve a dependency and return resolution metrics."""
    registry = resolution_registry(injector)
    key = normalize_dep_key(dep_key)
    key = registry.resolve_alias(key)
    start = time.perf_counter()

    cached_before = is_cached(
        injector._scope,
        key,
        registry.get(key, resolve_alias=False),
    )
    depth_token = RESOLUTION_MAX_DEPTH_VAR.set(0)
    try:
        instance = resolve(injector, key)
        max_depth = RESOLUTION_MAX_DEPTH_VAR.get()
    finally:
        RESOLUTION_MAX_DEPTH_VAR.reset(depth_token)

    cached_after = is_cached(
        injector._scope,
        key,
        registry.get(key, resolve_alias=False),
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
    injector: InjectorContext,
    dep: Mapping[str, object] | MapBackend,
    overrides: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Resolve a mapping of dependencies with overrides."""
    overrides = dict(overrides or {})
    resolved = {}
    for name, dep_type in dep.items():
        if name in overrides:
            resolved[name] = overrides[name]
            continue
        resolved[name] = resolve_dependency(injector, dep_type)
    resolved.update(overrides)
    return resolved


def resolve_dependency(injector: InjectorContext, dep_type: object) -> object:
    """Resolve a dependency from a type or key marker."""
    lazy_dep = lazy_target(dep_type)
    if lazy_dep is not None:
        target_key = normalize_dep_key(lazy_dep)
        registry = resolution_registry(injector)
        target_key = registry.resolve_alias(target_key)
        return make_lazy_instance(injector, target_key)

    if isinstance(dep_type, (TypeKey, NameKey)):
        return resolve(injector, dep_type)

    if isinstance(dep_type, type):
        return resolve(injector, TypeKey(dep_type))

    raise TypeError(f"Unsupported dependency type: {dep_type}")


def make_lazy_instance(injector: InjectorContext, dep_key: DepKey) -> object:
    """Create a lazy resolver for a dependency."""
    return make_lazy(
        dep_key,
        lambda: resolve_lazy(injector, dep_key),
    )


def resolve_precompiled(
    injector: InjectorContext,
    key: DepKey,
    reg: Registration,
) -> object:
    """Resolve a dependency using a precompiled registration."""
    stack = RESOLUTION_STACK_VAR.get()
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
    injector: InjectorContext,
    key: DepKey,
    reg: Registration,
    *,
    stack: tuple[DepKey, ...],
) -> object:
    """Resolve a dependency from a registry entry."""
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
    token = RESOLUTION_STACK_VAR.set((*stack, key))
    resolution_set = RESOLUTION_SET_VAR.get()
    set_token = RESOLUTION_SET_VAR.set(resolution_set | {key})
    max_depth = RESOLUTION_MAX_DEPTH_VAR.get()
    if stack_depth > max_depth:
        RESOLUTION_MAX_DEPTH_VAR.set(stack_depth)

    try:
        if not injector._hooks.has_listeners():
            return injector._scope.get_instance(
                key,
                reg,
                lambda: create_instance(injector, key, reg),
            )

        path = [cast("object", key_display(item)) for item in [*list(stack), key]]
        context = build_hook_context(
            injector._version,
            injector._graph_version,
            path,
            reg.scope.value,
            backend_info=injector._map_backend_info,
        )
        injector._hooks.emit_event(
            dependency_event(
                "di.resolve.start",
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
                    "di.resolve.error",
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
                "di.resolve.end",
                key,
                reg.scope.value,
                context,
                duration_ms=duration_ms,
            )
        )
        return instance
    finally:
        RESOLUTION_STACK_VAR.reset(token)
        RESOLUTION_SET_VAR.reset(set_token)
