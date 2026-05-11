"""Factory helpers for injector resolution.

Responsibility: Build constructor factories and create instances so DI stays explicit.
Usage: Used by resolve operations for instantiation.
Boundary: No registry mutations.
"""

# ============================================================================
# Imports
# ============================================================================

import inspect
from typing import TYPE_CHECKING
from typing import Any
from typing import Awaitable
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Tuple
from typing import Type
from typing import cast

import di_effect_core.markers.kinds as kinds
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.keys.core import DepKey
from di_effect_core.markers.spec import parse_param_annotation
from di_effect_core.registry.registration import Registration
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.runtime.wrapping import is_async_callable
from di_effect_core.typing.type_hints import get_type_hints_cached

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.protocols import AsyncInjectorContext
    from di_effect_core.injector.protocols import InjectorContext

# ============================================================================
# Types and Constants
# ============================================================================

_POST_INIT_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


def create_instance(_injector: 'InjectorContext', _key: DepKey, reg: Registration) -> object:
    """Create an instance using a registration factory."""
    instance = reg.factory()
    if hasattr(instance, '__post_init__'):
        try:
            instance.__post_init__()
        except _POST_INIT_EXCEPTIONS as exc:
            raise ContractError(f'post_init failed: {exc}') from exc
    return instance


def build_ctor_factory(
    injector: 'InjectorContext',
    cls: Type[Any],
) -> Tuple[Callable[[], object], Mapping[str, object]]:
    """Build a constructor factory that resolves DI parameters."""
    dep = _collect_dep_map(cls.__init__)

    def factory() -> object:
        resolved = _resolve_params(injector, dep)
        return cls(**resolved)

    return factory, dep


def build_provider_factory(
    injector: 'InjectorContext',
    provider: Callable[..., object],
) -> Tuple[Callable[[], object], Mapping[str, object]]:
    """Build a provider factory that resolves DI parameters."""
    if is_async_callable(provider):
        raise ContractError('Async factories are not supported in Injector')

    dep = _collect_dep_map(provider)

    def factory() -> object:
        resolved = _resolve_params(injector, dep)
        return provider(**resolved)

    return factory, dep


def build_ctor_factory_async(
    injector: 'AsyncInjectorContext',
    cls: Type[Any],
) -> Tuple[Callable[..., object], Mapping[str, object]]:
    """Build an async constructor factory that resolves DI parameters."""
    dep = _collect_dep_map(cls.__init__)

    async def factory() -> object:
        resolved = await _resolve_params_async(injector, dep)
        return cls(**resolved)

    return factory, dep


def build_provider_factory_async(
    injector: 'AsyncInjectorContext',
    provider: Callable[..., object],
) -> Tuple[Callable[..., object], Mapping[str, object]]:
    """Build an async provider factory that resolves DI parameters."""
    dep = _collect_dep_map(provider)
    is_async = is_async_callable(provider)

    async def factory() -> object:
        resolved = await _resolve_params_async(injector, dep)
        if is_async:
            async_provider = cast(Callable[..., Awaitable[object]], provider)
            return await async_provider(**resolved)
        return provider(**resolved)

    return factory, dep


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_dep_map(fn: Callable[..., object]) -> Dict[str, object]:
    """Collect injectable dependencies from annotated parameters."""
    sig = inspect.signature(fn)
    hints = get_type_hints_cached(fn)

    dep: Dict[str, object] = {}
    for name, param in sig.parameters.items():
        if name in ('self', 'cls'):
            continue
        if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            continue
        if name not in hints:
            continue
        param_type = hints[name]
        spec = parse_param_annotation(name, param_type)
        if spec.kind not in (kinds.KIND_INJECT, kinds.KIND_VALUE, kinds.KIND_CONFIG):
            continue
        target = spec.target
        if spec.kind == kinds.KIND_INJECT and spec.lazy and isinstance(target, type):
            lazy_type = cast(DynamicValue, Lazy)
            target = lazy_type[target]
        if target is None:
            continue
        dep[name] = target
    return dep


def _resolve_params(
    injector: 'InjectorContext',
    dep: Mapping[str, object],
) -> Dict[str, object]:
    """Resolve dependency mapping for a sync factory."""
    from di_effect_core.injector.resolve_ops.resolve import resolve_dependency

    return {name: resolve_dependency(injector, dep_type) for name, dep_type in dep.items()}


async def _resolve_params_async(
    injector: 'AsyncInjectorContext',
    dep: Mapping[str, object],
) -> Dict[str, object]:
    """Resolve dependency mapping for an async factory."""
    resolved: Dict[str, object] = {}
    for name, dep_type in dep.items():
        resolved[name] = await injector._resolve_dependency(dep_type)
    return resolved
