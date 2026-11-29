"""Factory helpers for injector resolution.

Responsibility: Build constructor factories and create instances so DI stays explicit.
Usage: Used by resolve operations for instantiation.
Boundary: No registry mutations.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import inspect
from collections.abc import Awaitable
from collections.abc import Callable
from collections.abc import Mapping
from contextlib import AbstractContextManager
from contextlib import contextmanager
from typing import TYPE_CHECKING
from typing import Any
from typing import cast

import attrs

from di_effect_core.computation.marker_contracts import dependency_items
from di_effect_core.computation.marker_contracts import infer_dependency_map
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.scope import Scope
from di_effect_core.runtime.wrapping import is_async_callable
from di_effect_core.scope.runtime.teardown import DeclaredTeardown

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from collections.abc import Generator

    from di_effect_core.injector.protocols import AsyncInjectorContext
    from di_effect_core.injector.protocols import InjectorContext

# ============================================================================
# Types and Constants
# ============================================================================

_POST_INIT_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


def create_instance(_injector: "InjectorContext", _key: DepKey, reg: Registration) -> object:
    """Create an instance using a registration factory."""
    return post_initialized(reg.factory())


def post_initialized(instance: object) -> object:
    """Run an instance's ``__post_init__``; a declared teardown runs it on the value it yields."""
    if isinstance(instance, DeclaredTeardown):
        return attrs.evolve(instance, initialize=_post_init)
    _post_init(instance)
    return instance


def teardown_form(
    provider: Callable[..., object],
    scope: Scope,
) -> Callable[..., AbstractContextManager[object]] | None:
    """Return the context-manager form of a provider that declares a teardown, or None.

    A generator function declares one, and so does a function decorated with
    ``contextlib.contextmanager``; the value it yields is the instance.
    """
    target = inspect.unwrap(provider)
    if inspect.isasyncgenfunction(target):
        raise TypeError(
            "An asynchronous generator provider is not supported: scopes end synchronously"
        )
    if not inspect.isgeneratorfunction(target):
        return None
    if scope == Scope.TRANSIENT:
        raise ValueError("A provider with a teardown needs a scope that ends, not transient")

    def declared(*args: object, **kwargs: object) -> AbstractContextManager[object]:
        made = provider(*args, **kwargs)
        if inspect.isgenerator(made):
            return _yielded(made)
        if isinstance(made, AbstractContextManager):
            return made
        raise TypeError(
            "A provider with a teardown must return a generator or a context manager, "
            f"not {type(made).__name__}"
        )

    return declared


def build_ctor_factory(
    injector: "InjectorContext",
    cls: type[Any],
) -> tuple[Callable[[], object], Mapping[str, object]]:
    """Build a constructor factory that resolves DI parameters."""
    dep = infer_dependency_map(cls.__init__).to_dict()

    def factory() -> object:
        resolved = _resolve_params(injector, dep)
        return cls(**resolved)

    return factory, dep


def build_provider_factory(
    injector: "InjectorContext",
    provider: Callable[..., object],
    *,
    scope: Scope,
) -> tuple[Callable[[], object], Mapping[str, object]]:
    """Build a provider factory that resolves DI parameters."""
    declared = teardown_form(provider, scope)
    if is_async_callable(provider):
        raise ContractError("Async factories are not supported in Injector")

    dep = infer_dependency_map(provider).to_dict()

    def factory() -> object:
        resolved = _resolve_params(injector, dep)
        if declared is not None:
            return DeclaredTeardown(declared(**resolved))
        return provider(**resolved)

    return factory, dep


def build_ctor_factory_async(
    injector: "AsyncInjectorContext",
    cls: type[Any],
) -> tuple[Callable[..., object], Mapping[str, object]]:
    """Build an async constructor factory that resolves DI parameters."""
    dep = infer_dependency_map(cls.__init__).to_dict()

    async def factory() -> object:
        resolved = await _resolve_params_async(injector, dep)
        return await asyncio.to_thread(cls, **resolved)

    return factory, dep


def build_provider_factory_async(
    injector: "AsyncInjectorContext",
    provider: Callable[..., object],
    *,
    scope: Scope,
) -> tuple[Callable[..., object], Mapping[str, object]]:
    """Build an async provider factory that resolves DI parameters."""
    declared = teardown_form(provider, scope)
    dep = infer_dependency_map(provider).to_dict()
    is_async = is_async_callable(provider)

    async def factory() -> object:
        resolved = await _resolve_params_async(injector, dep)
        if declared is not None:
            return DeclaredTeardown(declared(**resolved))
        if is_async:
            async_provider = cast("Callable[..., Awaitable[object]]", provider)
            return await async_provider(**resolved)
        return await asyncio.to_thread(provider, **resolved)

    return factory, dep


# ============================================================================
# Private Helpers
# ============================================================================


@contextmanager
def _yielded(generator: "Generator[object, Any, Any]") -> "Generator[object, None, None]":
    """Delegate to a provider's generator, whose one yield is the instance."""
    yield from generator


def _post_init(instance: object) -> None:
    """Call the instance's ``__post_init__`` when it has one."""
    post_init = getattr(instance, "__post_init__", None)
    if post_init is None:
        return
    try:
        cast("Callable[[], object]", post_init)()
    except _POST_INIT_EXCEPTIONS as exc:
        raise ContractError(f"post_init failed: {exc}") from exc


def _resolve_params(
    injector: "InjectorContext",
    dep: Mapping[str, object],
) -> dict[str, object]:
    """Resolve dependency mapping for a sync factory."""
    from di_effect_core.injector.resolve_ops.resolve import resolve_dependency

    return {
        name: resolve_dependency(injector, dep_type) for name, dep_type in dependency_items(dep)
    }


async def _resolve_params_async(
    injector: "AsyncInjectorContext",
    dep: Mapping[str, object],
) -> dict[str, object]:
    """Resolve dependency mapping for an async factory."""
    resolved: dict[str, object] = {}
    for name, dep_type in dependency_items(dep):
        resolved[name] = await injector._resolve_dependency(dep_type)
    return resolved
