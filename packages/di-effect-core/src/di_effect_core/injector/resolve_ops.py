"""Injector resolution operations."""

# ============================================================================
# Imports
# ============================================================================

import inspect
import time
from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Type
from typing import Union

from di_effect_compat.map_backend import MapBackend
from di_effect_core import markers
from di_effect_core.events import dependency_event
from di_effect_core.exceptions import ContractError
from di_effect_core.exceptions import DependencyCycleError
from di_effect_core.exceptions import DependencyNotFoundError
from di_effect_core.hooks import build_hook_context
from di_effect_core.injector.config import ResolutionMetrics
from di_effect_core.injector.resolution import _resolution_stack
from di_effect_core.injector.resolution import _resolve_lazy
from di_effect_core.injector.scopes import _is_cached
from di_effect_core.keys import DepKey
from di_effect_core.keys import NameKey
from di_effect_core.keys import TypeKey
from di_effect_core.keys import key_display
from di_effect_core.keys import normalize_dep_key
from di_effect_core.lazy import Lazy
from di_effect_core.lazy import lazy_target
from di_effect_core.lazy import make_lazy
from di_effect_core.registry import Registration
from di_effect_core.scope import current_scope_name
from di_effect_core.typing_utils import get_type_hints_cached

if TYPE_CHECKING:
    from di_effect_core.injector.core import Injector

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_ctor_factory',
    'create_instance',
    'make_lazy_instance',
    'resolve',
    'resolve_all',
    'resolve_dependency',
    'resolve_precompiled',
    'resolve_registered',
    'resolve_with_metrics',
]

# ============================================================================
# Public API
# ============================================================================


def resolve(injector: 'Injector', dep_key: DepKey) -> Any:
    key = normalize_dep_key(dep_key)
    key = injector._registry.resolve_alias(key)
    stack = _resolution_stack.get()

    if key in stack:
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
    injector: 'Injector',
    dep_key: DepKey,
) -> Tuple[Any, ResolutionMetrics]:
    key = normalize_dep_key(dep_key)
    key = injector._registry.resolve_alias(key)
    start = time.perf_counter()

    cached_before = _is_cached(
        injector._scope,
        key,
        injector._registry.get(key, resolve_alias=False),
    )
    instance = resolve(injector, key)
    cached_after = _is_cached(
        injector._scope,
        key,
        injector._registry.get(key, resolve_alias=False),
    )

    duration_ms = (time.perf_counter() - start) * 1000
    hits = 1 if cached_before or cached_after else 0
    misses = 0 if hits else 1

    metrics = ResolutionMetrics(
        resolution_time_ms=duration_ms,
        cache_hits=hits,
        cache_misses=misses,
        dependencies_resolved=1,
        compilation_time_ms=0.0,
    )
    return instance, metrics


def resolve_all(
    injector: 'Injector',
    dep: Union[Mapping[str, Any], MapBackend[str, Any]],
    overrides: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    overrides = dict(overrides or {})
    resolved = {}
    for name, dep_type in dep.items():
        if name in overrides:
            resolved[name] = overrides[name]
            continue
        resolved[name] = resolve_dependency(injector, dep_type)
    resolved.update(overrides)
    return resolved


def resolve_dependency(injector: 'Injector', dep_type: Any) -> Any:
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


def make_lazy_instance(injector: 'Injector', dep_key: DepKey) -> Any:
    return make_lazy(
        dep_key,
        lambda: _resolve_lazy(injector, dep_key),
    )


def resolve_precompiled(injector: 'Injector', key: DepKey, reg: Registration) -> Any:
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
    injector: 'Injector',
    key: DepKey,
    reg: Registration,
    *,
    stack: Tuple[DepKey, ...],
) -> Any:
    token = _resolution_stack.set((*stack, key))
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
        except (
            AttributeError,
            ContractError,
            DependencyNotFoundError,
            KeyError,
            LookupError,
            OSError,
            RuntimeError,
            TypeError,
            ValueError,
        ) as exc:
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


def create_instance(_injector: 'Injector', _key: DepKey, reg: Registration) -> Any:
    instance = reg.factory()
    if hasattr(instance, '__post_init__'):
        try:
            instance.__post_init__()  # type: ignore[attr-defined]
        except (AttributeError, RuntimeError, TypeError, ValueError) as exc:
            raise ContractError(f'post_init failed: {exc}') from exc
    return instance


def build_ctor_factory(
    injector: 'Injector',
    cls: Type[Any],
) -> Tuple[Callable[[], Any], Mapping[str, Any]]:
    init_sig = inspect.signature(cls.__init__)
    hints = get_type_hints_cached(cls.__init__)

    dep: Dict[str, Any] = {}
    for name, param in init_sig.parameters.items():
        if name in ('self', 'cls'):
            continue
        if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            continue
        if name not in hints:
            continue
        param_type = hints[name]
        spec = markers.parse_param_annotation(name, param_type)
        if spec.kind not in (markers.KIND_INJECT, markers.KIND_VALUE, markers.KIND_CONFIG):
            continue
        target = spec.target
        if spec.kind == markers.KIND_INJECT and spec.lazy and isinstance(target, type):
            target = Lazy[target]  # type: ignore[valid-type]
        if target is None:
            continue
        dep[name] = target

    def factory() -> Any:
        resolved = {name: resolve_dependency(injector, dep_type) for name, dep_type in dep.items()}
        return cls(**resolved)

    return factory, dep
