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
from typing import Any
from typing import Callable
from typing import Optional
from typing import cast

from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available

# ============================================================================
# Dependency Guard
# ============================================================================

_MAKEFUN = optional('makefun')
_WRAPT = optional('wrapt')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'is_async_callable',
    'wraps',
    'wraps_async_or_sync',
    'wraps_async_only',
]

# ============================================================================
# Public API
# ============================================================================


def is_async_callable(func: Any) -> bool:
    """Return True when a callable resolves to async.

    Args:
        func (Any): Callable or callable-like object.

    Returns:
        bool: True if the callable is async or wraps an async callable.
    """
    target = func
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        target = inspect.unwrap(target)
    while isinstance(target, functools.partial):
        target = target.func
    if inspect.iscoroutinefunction(target):
        return True
    if callable(target):
        return inspect.iscoroutinefunction(target.__call__)
    return False


def wraps(
    wrapped: Callable[..., Any], *, feature: str = 'wraps', **kwargs: Any
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Return a decorator that preserves signatures.

    Args:
        wrapped (Callable[..., Any]): Callable being wrapped.
        feature (str): Feature label for optional dependency errors.
        **kwargs (Any): Forwarded keyword arguments for the wrapper.

    Returns:
        Callable[[Callable[..., Any]], Callable[..., Any]]: Decorator that preserves metadata/signature when possible.

    Notes:
        Prefers makefun or wrapt when available, otherwise functools.wraps.
    """
    if optional_available(_MAKEFUN):
        makefun = _MAKEFUN.require(feature)
        return cast(
            Callable[[Callable[..., Any]], Callable[..., Any]], makefun.wraps(wrapped, **kwargs)
        )
    if optional_available(_WRAPT):
        return _wrapt_wraps(wrapped, feature=feature, **kwargs)
    return functools.wraps(wrapped, **kwargs)


def wraps_async_or_sync(
    wrapped: Callable[..., Any],
    *,
    async_handler: Callable[..., Any],
    sync_handler: Callable[..., Any],
    feature: str = 'wraps_async_or_sync',
) -> Callable[..., Any]:
    """Wrap a callable and dispatch to async/sync handlers.

    Args:
        wrapped (Callable[..., Any]): Callable being wrapped.
        async_handler (Callable[..., Any]): Handler for async callables.
        sync_handler (Callable[..., Any]): Handler for sync callables.
        feature (str): Feature label for optional dependency errors.

    Returns:
        Callable[..., Any]: Wrapper function matching the sync/async nature of the target.
    """
    if is_async_callable(wrapped):

        @wraps(wrapped, feature=feature)
        async def _async_wrapper(*args: Any, **kwargs: Any) -> Any:
            return await async_handler(*args, **kwargs)

        return _async_wrapper

    @wraps(wrapped, feature=feature)
    def _sync_wrapper(*args: Any, **kwargs: Any) -> Any:
        return sync_handler(*args, **kwargs)

    return _sync_wrapper


def wraps_async_only(
    wrapped: Callable[..., Any],
    *,
    async_handler: Callable[..., Any],
    feature: str = 'wraps_async_only',
    error_message: Optional[str] = None,
) -> Callable[..., Any]:
    """Wrap a callable, raising TypeError when applied to sync functions.

    Args:
        wrapped (Callable[..., Any]): Callable being wrapped.
        async_handler (Callable[..., Any]): Handler for async callables.
        feature (str): Feature label for optional dependency errors.
        error_message (Optional[str]): Optional error message override.

    Returns:
        Callable[..., Any]: Wrapper that enforces async-only behavior.
    """
    if error_message is None:
        if feature and feature != 'wraps_async_only':
            error_message = f'{feature} only supports async functions'
        else:
            error_message = 'This decorator only supports async functions'

    def _sync_handler(*_args: Any, **_kwargs: Any) -> Any:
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
    wrapped: Callable[..., Any], *, feature: str, **kwargs: Any
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Return wrapt wraps.

    Args:
        wrapped (Callable[..., Any]): Input wrapped.
        feature (str): Input feature.
        **kwargs (Any): Keyword arguments.

    Returns:
        Callable[[Callable[..., Any]], Callable[..., Any]]: Computed result.
    """
    wrapt = _WRAPT.require(feature)

    def decorator(wrapper: Callable[..., Any]) -> Callable[..., Any]:
        def _call(
            _wrapped: Callable[..., Any],
            instance: Any,
            args: tuple,
            call_kwargs: dict,
        ) -> Any:
            if instance is None:
                return wrapper(*args, **call_kwargs)
            return wrapper(instance, *args, **call_kwargs)

        wrapped_fn = cast(Callable[..., Any], wrapt.FunctionWrapper(wrapped, _call))

        update_kwargs: dict = {}
        if 'assigned' in kwargs:
            update_kwargs['assigned'] = kwargs['assigned']
        if 'updated' in kwargs:
            update_kwargs['updated'] = kwargs['updated']

        if update_kwargs:
            return functools.update_wrapper(wrapped_fn, wrapped, **update_kwargs)
        return functools.update_wrapper(wrapped_fn, wrapped)

    return cast(Callable[[Callable[..., Any]], Callable[..., Any]], decorator)
