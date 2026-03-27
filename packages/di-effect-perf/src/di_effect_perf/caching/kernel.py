"""Cache keying and wrapper helpers.

Responsibility: Define cache keys and wrapper policies for perf caching.
Usage: Use to wrap expensive computations with caches.
Boundary: Does not select cache backends.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import inspect

# Pickle is used only for cache key hashing.
import pickle  # nosec B403
from typing import Any
from typing import Callable
from typing import Optional

from di_effect_core.result.base import Result
from di_effect_core.result.result_predicates import is_result_instance
from di_effect_core.runtime.wrapping import wraps
from di_effect_core.runtime.wrapping import wraps_async_only

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'make_cache_key',
    'resolve_key_func',
    'is_cache_hit_not_none',
    'sync_cached_call',
    'async_cached_call',
    'build_async_cache_decorator',
    'build_async_cached_wrapper',
    'build_sync_cached_wrapper',
]

# ============================================================================
# Types and Constants
# ============================================================================

_MISSING = object()

# ============================================================================
# Public API
# ============================================================================


def make_cache_key(func: Callable, args: tuple, kwargs: dict) -> str:
    """Generate cache key from function and arguments.

    Args:
        func (Callable): Function whose invocation should be cached.
        args (tuple): Positional arguments passed to the function.
        kwargs (dict): Keyword arguments passed to the function.

    Returns:
        str: Deterministic cache key for the invocation.
    """
    qualname = getattr(func, '__qualname__', getattr(func, '__name__', type(func).__name__))
    parts = [func.__module__, qualname]

    for arg in args:
        parts.append(_serialize_arg(arg))

    for key in sorted(kwargs.keys()):
        parts.append(f'{key}={_serialize_arg(kwargs[key])}')

    key_str = ':'.join(parts)
    return hashlib.sha256(key_str.encode()).hexdigest()


def resolve_key_func(key_func: Optional[Callable]) -> Callable:
    """Pick key function or default to `make_cache_key`.

    Args:
        key_func (Optional[Callable]): Optional cache key generator override.

    Returns:
        Callable: Active cache key generator.
    """
    return key_func or make_cache_key


def is_cache_hit_not_none(value: Any) -> bool:
    """Treat `None` as cache miss.

    Args:
        value (Any): Cached value to inspect.

    Returns:
        bool: `True` when the value should be treated as a cache hit.
    """
    return value is not None


def sync_cached_call(
    cache_key: str,
    getter: Callable[[str], Any],
    setter: Callable[[str, Any], None],
    compute: Callable[[], Any],
    cache_errors: bool,
    is_cached: Optional[Callable[[Any], bool]] = None,
) -> Any:
    """Run a synchronous cache flow: get -> compute -> set.

    Args:
        cache_key (str): Cache key for the current invocation.
        getter (Callable[[str], Any]): Cache getter callable.
        setter (Callable[[str, Any], None]): Cache setter callable.
        compute (Callable[[], Any]): Computation executed on cache miss.
        cache_errors (bool): Whether error-like results should be cached.
        is_cached (Optional[Callable[[Any], bool]]): Optional predicate used to detect cache hits.

    Returns:
        Any: Cached or freshly computed result.
    """
    cached_value = getter(cache_key)
    cached_check = _resolve_cached_checker(is_cached)
    if cached_check(cached_value):
        return cached_value

    result = compute()
    if _should_cache_result(result, cache_errors):
        setter(cache_key, result)
    return result


async def async_cached_call(
    cache_key: str,
    getter: Callable[[str], Any],
    setter: Callable[[str, Any], Any],
    compute: Callable[[], Any],
    cache_errors: bool,
    is_cached: Optional[Callable[[Any], bool]] = None,
) -> Any:
    """Run an asynchronous cache flow: get -> compute -> set.

    Args:
        cache_key (str): Cache key for the current invocation.
        getter (Callable[[str], Any]): Async-compatible cache getter callable.
        setter (Callable[[str, Any], Any]): Async-compatible cache setter callable.
        compute (Callable[[], Any]): Async computation executed on cache miss.
        cache_errors (bool): Whether error-like results should be cached.
        is_cached (Optional[Callable[[Any], bool]]): Optional predicate used to detect cache hits.

    Returns:
        Any: Cached or freshly computed result.
    """
    cached_value = await getter(cache_key)
    cached_check = _resolve_cached_checker(is_cached)
    if cached_check(cached_value):
        return cached_value

    result = await compute()
    if _should_cache_result(result, cache_errors):
        await setter(cache_key, result)
    return result


def build_async_cached_wrapper(
    func: Callable[..., Any],
    key_generator: Callable,
    getter: Callable[[str], Any],
    setter: Callable[[str, Any], Any],
    cache_errors: bool,
    *,
    feature: Optional[str],
    is_cached: Optional[Callable[[Any], bool]] = None,
) -> Callable[..., Any]:
    """Create an async cache wrapper using `async_cached_call`.

    Args:
        func (Callable[..., Any]): Target async function.
        key_generator (Callable): Cache key generator.
        getter (Callable[[str], Any]): Async-compatible cache getter callable.
        setter (Callable[[str, Any], Any]): Async-compatible cache setter callable.
        cache_errors (bool): Whether error-like results should be cached.
        feature (Optional[str]): Optional feature label for instrumentation.
        is_cached (Optional[Callable[[Any], bool]]): Optional predicate used to detect cache hits.

    Returns:
        Callable[..., Any]: Wrapped async callable with caching.
    """

    async def _call(*args: Any, **kwargs: Any) -> Any:
        norm_args, norm_kwargs = _normalize_call_args(func, args, kwargs)
        cache_key = key_generator(func, norm_args, norm_kwargs)

        async def _compute() -> Any:
            return await func(*args, **kwargs)

        return await async_cached_call(
            cache_key,
            getter,
            setter,
            _compute,
            cache_errors,
            is_cached=is_cached,
        )

    if feature:

        @wraps(func, feature=feature)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            return await _call(*args, **kwargs)

        return wrapper

    return _call


def build_async_cache_decorator(
    func: Callable[..., Any],
    *,
    key_func: Optional[Callable],
    getter: Callable[[str], Any],
    setter: Callable[[str, Any], Any],
    cache_errors: bool,
    feature: str,
    is_cached: Optional[Callable[[Any], bool]] = None,
) -> Callable[..., Any]:
    """Build an async cache decorator for a function.

    Args:
        func (Callable[..., Any]): Target async function.
        key_func (Optional[Callable]): Cache key generator override.
        getter (Callable[[str], Any]): Cache getter callable.
        setter (Callable[[str, Any], Any]): Cache setter callable.
        cache_errors (bool): Whether to cache raised errors.
        feature (str): Feature name for instrumentation.
        is_cached (Optional[Callable[[Any], bool]]): Optional predicate to detect cached values.

    Returns:
        Callable[..., Any]: Decorated async function.
    """
    key_generator = resolve_key_func(key_func)
    async_handler = build_async_cached_wrapper(
        func,
        key_generator,
        getter,
        setter,
        cache_errors,
        feature=None,
        is_cached=is_cached,
    )
    return wraps_async_only(
        func,
        async_handler=async_handler,
        feature=feature,
    )


def build_sync_cached_wrapper(
    func: Callable[..., Any],
    key_generator: Callable,
    getter: Callable[[str], Any],
    setter: Callable[[str, Any], Any],
    cache_errors: bool,
    *,
    feature: Optional[str],
    is_cached: Optional[Callable[[Any], bool]] = None,
) -> Callable[..., Any]:
    """Create a sync cache wrapper using `sync_cached_call`.

    Args:
        func (Callable[..., Any]): Target sync function.
        key_generator (Callable): Cache key generator.
        getter (Callable[[str], Any]): Cache getter callable.
        setter (Callable[[str, Any], Any]): Cache setter callable.
        cache_errors (bool): Whether error-like results should be cached.
        feature (Optional[str]): Optional feature label for instrumentation.
        is_cached (Optional[Callable[[Any], bool]]): Optional predicate used to detect cache hits.

    Returns:
        Callable[..., Any]: Wrapped sync callable with caching.
    """

    def _call(*args: Any, **kwargs: Any) -> Any:
        norm_args, norm_kwargs = _normalize_call_args(func, args, kwargs)
        cache_key = key_generator(func, norm_args, norm_kwargs)
        return sync_cached_call(
            cache_key,
            getter,
            setter,
            lambda: func(*args, **kwargs),
            cache_errors,
            is_cached=is_cached,
        )

    if feature:

        @wraps(func, feature=feature)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            return _call(*args, **kwargs)

        return wrapper

    return _call


# ============================================================================
# Private Helpers
# ============================================================================


def _serialize_arg(arg: Any) -> str:
    """Serialize argument for cache key.

    Args:
        arg (Any): Argument value to serialize.

    Returns:
        str: Stable serialized representation for cache keys.
    """
    try:
        if isinstance(arg, (str, int, float, bool, type(None))):
            return repr(arg)
        return hashlib.sha256(pickle.dumps(arg)).hexdigest()  # nosec B301
    except (AttributeError, TypeError, ValueError, pickle.PickleError):
        return type(arg).__name__


def _normalize_call_args(func: Callable[..., Any], args: tuple, kwargs: dict) -> tuple:
    """Normalize call args.

    Args:
        func (Callable[..., Any]): Callable whose signature should be applied.
        args (tuple): Positional arguments passed to the callable.
        kwargs (dict): Keyword arguments passed to the callable.

    Returns:
        tuple: Normalized positional and keyword arguments tuple.
    """
    try:
        signature = inspect.signature(func)
    except (TypeError, ValueError):
        return args, kwargs
    try:
        bound = signature.bind_partial(*args, **kwargs)
    except TypeError:
        return args, kwargs

    positional = []
    keyword = {}
    for name, param in signature.parameters.items():
        if name not in bound.arguments:
            continue
        value = bound.arguments[name]
        if param.kind in (
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        ):
            positional.append(value)
        elif param.kind is inspect.Parameter.VAR_POSITIONAL:
            positional.extend(value)
        elif param.kind is inspect.Parameter.KEYWORD_ONLY:
            keyword[name] = value
        else:
            keyword.update(value)
    return tuple(positional), keyword


def _is_result_instance(value: Any) -> bool:
    """Return whether a value behaves like a `Result` instance.

    Args:
        value (Any): Value to inspect.

    Returns:
        bool: `True` when the value behaves like a `Result`.
    """
    try:
        return is_result_instance(value) or isinstance(value, Result)
    except (AttributeError, RuntimeError, TypeError, ValueError):
        return False


def _should_cache_result(result: Any, cache_errors: bool) -> bool:
    """Return whether a result should be cached.

    Args:
        result (Any): Computation result to inspect.
        cache_errors (bool): Whether error-like results should be cached.

    Returns:
        bool: `True` when the result should be cached.
    """
    if _is_result_instance(result):
        return result.is_success() or cache_errors
    if hasattr(result, 'is_right'):
        return bool(result.is_right) or cache_errors
    return True


def _resolve_cached_checker(is_cached: Optional[Callable[[Any], bool]]) -> Callable[[Any], bool]:
    """Resolve cached checker.

    Args:
        is_cached (Optional[Callable[[Any], bool]]): Optional cache-hit predicate override.

    Returns:
        Callable[[Any], bool]: Active predicate used to detect cache hits.
    """
    if is_cached is not None:
        return is_cached
    return lambda value: value is not _MISSING
