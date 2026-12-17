"""Runtime cache helpers.

Responsibility: Provide cache-keying, cache wrappers, and async cache contracts for runtime flows.
Usage: Use to wrap sync or async callables with in-process caches or cache backends.
Boundary: No provider-specific cache clients.
"""

# Pickle is used only for cache key hashing and trusted in-process payloads.

# ============================================================================
# Imports
# ============================================================================

import asyncio
import inspect
import pickle  # nosec B403
import sys
import threading
import weakref
from abc import ABC
from abc import abstractmethod
from annotationlib import Format
from collections.abc import Awaitable
from collections.abc import Callable
from typing import TYPE_CHECKING
from typing import Protocol
from typing import cast

from attrs import field
from attrs import mutable
from cachetools import LFUCache
from cachetools import LRUCache
from cachetools import TTLCache

from di_effect_core.concurrency.asyncio import get_loop_resource
from di_effect_core.result.base import Result
from di_effect_core.result.predicates import is_result_instance
from di_effect_core.runtime.fingerprints.content import digest_bytes
from di_effect_core.runtime.fingerprints.content import digest_text
from di_effect_core.runtime.wrapping import wraps
from di_effect_core.runtime.wrapping import wraps_async_only
from di_effect_core.runtime.wrapping import wraps_async_or_sync

if TYPE_CHECKING:
    from di_effect_core.typing.dynamic import DynamicValue

# ============================================================================
# Types and Constants
# ============================================================================

_MISSING = object()

# ============================================================================
# Public API
# ============================================================================


def make_cache_key(func: Callable, args: tuple, kwargs: dict) -> str:
    """Generate cache key from function and arguments."""
    qualname = getattr(func, "__qualname__", getattr(func, "__name__", type(func).__name__))
    parts = [func.__module__, qualname]

    parts.extend(_serialize_arg(arg) for arg in args)

    parts.extend(f"{key}={_serialize_arg(kwargs[key])}" for key in sorted(kwargs.keys()))

    return digest_text(":".join(parts))


def is_cache_hit_not_none(value: object) -> bool:
    """Treat ``None`` as cache miss."""
    return value is not None


class AsyncCacheBase(ABC):
    """Async cache base with a shared ``cached()`` implementation."""

    cache_feature = "runtime.cached_async"

    @staticmethod
    def cache_is_cached(value: object) -> bool:
        """Return True when the value represents a cache hit."""
        return is_cache_hit_not_none(value)

    @abstractmethod
    async def get(self, key: str) -> object | None:
        """Fetch a cached value by key."""

    @abstractmethod
    async def set(self, key: str, value: object, ttl: int | None = None) -> None:
        """Store a cached value by key."""

    def cached[**P, R](
        self,
        ttl: int | None = None,
        key_func: Callable | None = None,
        cache_errors: bool = False,
        *,
        is_cached: Callable[[object], bool] | None = None,
    ) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
        """Cache decorator using this cache backend."""

        def decorator(func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
            async def _set(cache_key: str, value: object) -> None:
                await self.set(cache_key, value, ttl)

            return build_async_cache_decorator(
                func,
                key_func=key_func,
                getter=self.get,
                setter=_set,
                cache_errors=cache_errors,
                feature=self.cache_feature,
                is_cached=_resolve_cached_checker(is_cached or self.cache_is_cached),
            )

        return decorator


def build_async_cached_wrapper[**P, R](
    func: Callable[P, Awaitable[R]],
    key_generator: Callable,
    getter: Callable[[str], Awaitable[object]],
    setter: Callable[[str, object], Awaitable[None]],
    cache_errors: bool,
    *,
    feature: str | None,
    is_cached: Callable[[object], bool] | None = None,
) -> Callable[P, Awaitable[R]]:
    """Create an async cache wrapper using the shared async cache flow."""

    async def _call(*args: P.args, **kwargs: P.kwargs) -> object:
        norm_args, norm_kwargs = _normalize_call_args(func, args, kwargs)
        try:
            cache_key = key_generator(func, norm_args, norm_kwargs)
        except _UncacheableArgumentError:
            return await func(*args, **kwargs)

        async def _compute() -> object:
            return await func(*args, **kwargs)

        return await _async_cached_call(
            cache_key,
            getter,
            setter,
            _compute,
            cache_errors,
            is_cached=is_cached,
        )

    if feature:

        @wraps(func, feature=feature)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> object:
            return await _call(*args, **kwargs)

        return cast("Callable[P, Awaitable[R]]", wrapper)

    return cast("Callable[P, Awaitable[R]]", _call)


def build_async_cache_decorator[**P, R](
    func: Callable[P, Awaitable[R]],
    *,
    key_func: Callable | None,
    getter: Callable[[str], Awaitable[object]],
    setter: Callable[[str, object], Awaitable[None]],
    cache_errors: bool,
    feature: str,
    is_cached: Callable[[object], bool] | None = None,
) -> Callable[P, Awaitable[R]]:
    """Build an async cache decorator for a function."""
    key_generator = _resolve_key_func(key_func)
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


def build_sync_cached_wrapper[**P, R](
    func: Callable[P, R],
    key_generator: Callable,
    getter: Callable[[str], object],
    setter: Callable[[str, object], None],
    cache_errors: bool,
    *,
    feature: str | None,
    is_cached: Callable[[object], bool] | None = None,
) -> Callable[P, R]:
    """Create a sync cache wrapper using the shared sync cache flow."""

    def _call(*args: P.args, **kwargs: P.kwargs) -> object:
        norm_args, norm_kwargs = _normalize_call_args(func, args, kwargs)
        try:
            cache_key = key_generator(func, norm_args, norm_kwargs)
        except _UncacheableArgumentError:
            return func(*args, **kwargs)
        return _sync_cached_call(
            cache_key,
            getter,
            setter,
            lambda: func(*args, **kwargs),
            cache_errors,
            is_cached=is_cached,
        )

    if feature:

        @wraps(func, feature=feature)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> object:
            return _call(*args, **kwargs)

        return cast("Callable[P, R]", wrapper)

    return cast("Callable[P, R]", _call)


def cached[**P, R](
    maxsize: int = 128,
    strategy: str = "lru",
    ttl: float | None = None,
    key_func: Callable | None = None,
    cache_errors: bool = False,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Cache decorator for sync or async callables.

    By default, only caches successful results. Failed results are not cached unless
    ``cache_errors=True``.

    """
    cache = _build_cache(strategy, maxsize, ttl)

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        key_generator = _resolve_key_func(key_func)

        def _cache_info() -> dict:
            return {
                "size": len(cache),
                "maxsize": maxsize,
                "strategy": strategy,
            }

        async_locks = weakref.WeakKeyDictionary()
        async_locks_lock = threading.Lock()

        def _get_async_lock() -> asyncio.Lock:
            return cast(
                "asyncio.Lock",
                get_loop_resource(
                    async_locks,
                    async_locks_lock,
                    asyncio.Lock,
                ),
            )

        async def _get_async(cache_key: str) -> object:
            lock = _get_async_lock()
            async with lock:
                return cache.get(cache_key, _MISSING)

        async def _set_async(cache_key: str, value: object) -> None:
            lock = _get_async_lock()
            async with lock:
                cache[cache_key] = value

        def _get_sync(cache_key: str) -> object:
            return cache.get(cache_key, _MISSING)

        def _set_sync(cache_key: str, value: object) -> None:
            cache[cache_key] = value

        async_handler = build_async_cached_wrapper(
            cast("Callable[..., Awaitable[object]]", func),
            key_generator,
            _get_async,
            _set_async,
            cache_errors,
            feature=None,
        )

        sync_handler = build_sync_cached_wrapper(
            func,
            key_generator,
            _get_sync,
            _set_sync,
            cache_errors,
            feature=None,
        )

        wrapper = cast(
            "DynamicValue",
            wraps_async_or_sync(
                func,
                async_handler=async_handler,
                sync_handler=sync_handler,
                feature="runtime.cached",
            ),
        )
        wrapper.cache = cache
        wrapper.cache_clear = cache.clear
        wrapper.cache_info = _cache_info
        return cast("Callable[P, R]", wrapper)

    return decorator


def memoize[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    """Simple memoization decorator using an unbounded LRU cache."""
    return cached(maxsize=sys.maxsize, strategy="lru")(func)


@mutable
class CacheInvalidator:
    """Helper for cache invalidation patterns."""

    caches: dict = field(factory=dict)

    def register[**P, R](self, namespace: str) -> Callable[[Callable[P, R]], Callable[P, R]]:
        """Register a cached function in a namespace."""

        def decorator(func: Callable[P, R]) -> Callable[P, R]:
            if namespace not in self.caches:
                self.caches[namespace] = []
            if hasattr(func, "cache"):
                self.caches[namespace].append(func)
            return func

        return decorator

    def invalidate(self, namespace: str) -> None:
        """Invalidate all caches in a namespace."""
        if namespace in self.caches:
            for func in self.caches[namespace]:
                if hasattr(func, "cache_clear"):
                    func.cache_clear()

    def invalidate_all(self) -> None:
        """Invalidate all registered caches."""
        for namespace in self.caches:
            self.invalidate(namespace)


# ============================================================================
# Private Helpers
# ============================================================================


class _CacheStore(Protocol):
    """Minimal mutable cache store protocol shared by cachetools backends."""

    def __len__(self) -> int:
        """Return cache size."""
        ...

    def get(self, key: str, default: object = None) -> object:
        """Return cached value or default."""
        ...

    def __setitem__(self, key: str, value: object) -> None:
        """Store one cache value."""
        ...

    def clear(self) -> None:
        """Clear the cache."""
        ...


class _UncacheableArgumentError(Exception):
    """Raised when a call argument cannot be serialized into a cache key."""


def _serialize_arg(arg: object) -> str:
    """Serialize an argument for cache-key generation."""
    try:
        if isinstance(arg, (str, int, float, bool, type(None))):
            return repr(arg)
        return digest_bytes(pickle.dumps(arg))  # nosec B301
    except (AttributeError, TypeError, ValueError, pickle.PickleError) as exc:
        raise _UncacheableArgumentError(type(arg).__name__) from exc


def _normalize_call_args(func: Callable[..., object], args: tuple, kwargs: dict) -> tuple:
    """Normalize call arguments based on the callable signature."""
    try:
        signature = inspect.signature(func, annotation_format=Format.FORWARDREF)
    except TypeError, ValueError:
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


def _is_result_instance(value: object) -> bool:
    """Return whether a value behaves like a ``Result`` instance."""
    try:
        return is_result_instance(value) or isinstance(value, Result)
    except AttributeError, RuntimeError, TypeError, ValueError:
        return False


def _should_cache_result(result: object, cache_errors: bool) -> bool:
    """Return whether a result should be cached."""
    if _is_result_instance(result):
        return cast("DynamicValue", result).is_success() or cache_errors
    if hasattr(result, "is_right"):
        return bool(result.is_right) or cache_errors
    return True


def _resolve_cached_checker(
    is_cached: Callable[[object], bool] | None,
) -> Callable[[object], bool]:
    """Resolve the predicate used to detect cache hits."""
    if is_cached is not None:
        return is_cached
    return lambda value: value is not _MISSING


def _resolve_key_func(key_func: Callable | None) -> Callable:
    """Pick key function or default to ``make_cache_key``."""
    return key_func or make_cache_key


def _sync_cached_call(
    cache_key: str,
    getter: Callable[[str], object],
    setter: Callable[[str, object], None],
    compute: Callable[[], object],
    cache_errors: bool,
    is_cached: Callable[[object], bool] | None = None,
) -> object:
    """Run a synchronous cache flow: get -> compute -> set."""
    cached_value = getter(cache_key)
    cached_check = _resolve_cached_checker(is_cached)
    if cached_check(cached_value):
        return cached_value

    result = compute()
    if _should_cache_result(result, cache_errors):
        setter(cache_key, result)
    return result


async def _async_cached_call(
    cache_key: str,
    getter: Callable[[str], Awaitable[object]],
    setter: Callable[[str, object], Awaitable[None]],
    compute: Callable[[], Awaitable[object]],
    cache_errors: bool,
    is_cached: Callable[[object], bool] | None = None,
) -> object:
    """Run an asynchronous cache flow: get -> compute -> set."""
    cached_value = await getter(cache_key)
    cached_check = _resolve_cached_checker(is_cached)
    if cached_check(cached_value):
        return cached_value

    result = await compute()
    if _should_cache_result(result, cache_errors):
        await setter(cache_key, result)
    return result


def _build_cache(strategy: str, maxsize: int, ttl: float | None) -> _CacheStore:
    """Create a cache instance for the selected strategy."""
    if strategy == "lru":
        return cast("_CacheStore", LRUCache[str, object](maxsize=maxsize))
    if strategy == "lfu":
        return cast("_CacheStore", LFUCache[str, object](maxsize=maxsize))
    if strategy == "ttl":
        return cast(
            "_CacheStore",
            TTLCache[str, object, float](maxsize=maxsize, ttl=300.0 if ttl is None else ttl),
        )
    msg = f"Unknown cache strategy: {strategy}"
    raise ValueError(msg)
