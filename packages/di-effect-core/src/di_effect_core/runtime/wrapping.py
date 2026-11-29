"""Decorator helpers for wrapping callables.

Responsibility: Provide wrappers that preserve signatures so call sites stay consistent.
Usage: Use to wrap sync or async callables safely.
Boundary: No behavior changes beyond wrapping.
"""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import functools
import inspect
from collections.abc import Awaitable
from collections.abc import Callable
from collections.abc import Iterable
from typing import cast

from di_effect_core.optional.core import optional_available
from di_effect_core.optional.probes import core_optional_dependency
from di_effect_core.optional.registry import DEPENDENCY_MAKEFUN
from di_effect_core.optional.registry import DEPENDENCY_WRAPT

# ============================================================================
# Types and Constants
# ============================================================================

_MAKEFUN = core_optional_dependency(DEPENDENCY_MAKEFUN)
_WRAPT = core_optional_dependency(DEPENDENCY_WRAPT)

# ============================================================================
# Public API
# ============================================================================


def is_async_callable(func: object) -> bool:
    """Return True when a callable resolves to async."""
    target = func
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        if callable(target):
            target = inspect.unwrap(target)
    while isinstance(target, functools.partial):
        target = target.func
    if inspect.iscoroutinefunction(target):
        return True
    if callable(target):
        return inspect.iscoroutinefunction(target.__call__)
    return False


def wraps[**P, R](
    wrapped: Callable[P, object], *, feature: str = "wraps", **kwargs: object
) -> Callable[[Callable[..., R]], Callable[P, R]]:
    """Return a decorator that preserves signatures.

    The decorated wrapper takes the parameters of ``wrapped`` and keeps its own return type.

    Notes:
        Prefers makefun or wrapt when available, otherwise functools.wraps.
    """
    if optional_available(_MAKEFUN):
        makefun = _MAKEFUN.require(feature)
        decorator = makefun.wraps(wrapped, **kwargs)
    elif optional_available(_WRAPT):
        decorator = _wrapt_wraps(wrapped, feature=feature, **kwargs)
    else:
        decorator = _stdlib_wraps(wrapped, kwargs)
    return cast("Callable[[Callable[..., R]], Callable[P, R]]", decorator)


def wraps_async_or_sync[**P, R](
    wrapped: Callable[P, R],
    *,
    async_handler: Callable[..., Awaitable[object]],
    sync_handler: Callable[..., object],
    feature: str = "wraps_async_or_sync",
) -> Callable[P, R]:
    """Wrap a callable and dispatch to async/sync handlers.

    The handlers keep the return type of ``wrapped``; a caller whose handlers change it casts the
    result.
    """
    if is_async_callable(wrapped):

        @wraps(wrapped, feature=feature)
        async def _async_wrapper(*args: object, **kwargs: object) -> object:
            return await async_handler(*args, **kwargs)

        return cast("Callable[P, R]", _async_wrapper)

    @wraps(wrapped, feature=feature)
    def _sync_wrapper(*args: object, **kwargs: object) -> object:
        return sync_handler(*args, **kwargs)

    return cast("Callable[P, R]", _sync_wrapper)


def wraps_async_only[**P, R](
    wrapped: Callable[P, R],
    *,
    async_handler: Callable[..., Awaitable[object]],
    feature: str = "wraps_async_only",
    error_message: str | None = None,
) -> Callable[P, R]:
    """Wrap a callable, raising TypeError when applied to sync functions."""
    if error_message is None:
        if feature and feature != "wraps_async_only":
            error_message = f"{feature} only supports async functions"
        else:
            error_message = "This decorator only supports async functions"

    def _sync_handler(*_args: object, **_kwargs: object) -> object:
        raise TypeError(error_message)

    return wraps_async_or_sync(
        wrapped,
        async_handler=async_handler,
        sync_handler=_sync_handler,
        feature=feature,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _wrapt_wraps(
    wrapped: Callable[..., object], *, feature: str, **kwargs: object
) -> Callable[[Callable[..., object]], Callable[..., object]]:
    """Return wrapt wraps."""
    wrapt = _WRAPT.require(feature)

    def decorator(wrapper: Callable[..., object]) -> Callable[..., object]:
        def _call(
            _wrapped: Callable[..., object],
            instance: object,
            args: tuple,
            call_kwargs: dict,
        ) -> object:
            if instance is None:
                return wrapper(*args, **call_kwargs)
            return wrapper(instance, *args, **call_kwargs)

        wrapped_fn = cast("Callable[..., object]", wrapt.FunctionWrapper(wrapped, _call))

        update_kwargs: dict = {}
        if "assigned" in kwargs:
            update_kwargs["assigned"] = kwargs["assigned"]
        if "updated" in kwargs:
            update_kwargs["updated"] = kwargs["updated"]

        if update_kwargs:
            return functools.update_wrapper(wrapped_fn, wrapped, **update_kwargs)
        return functools.update_wrapper(wrapped_fn, wrapped)

    return cast("Callable[[Callable[..., object]], Callable[..., object]]", decorator)


def _stdlib_wraps(
    wrapped: Callable[..., object], kwargs: dict
) -> Callable[[Callable[..., object]], Callable[..., object]]:
    """Return functools.wraps with typed optional keyword overrides."""
    assigned = cast("Iterable[str]", kwargs.get("assigned", functools.WRAPPER_ASSIGNMENTS))
    updated = cast("Iterable[str]", kwargs.get("updated", functools.WRAPPER_UPDATES))
    return functools.wraps(wrapped, assigned=assigned, updated=updated)
