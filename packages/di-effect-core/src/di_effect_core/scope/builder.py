"""Scope context builder helpers.

Responsibility: Provide ContextBuilder utilities so call sites stay consistent.
Usage: Wrap handlers with scoped context injection.
Boundary: No injector resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import Awaitable
from typing import Callable
from typing import Iterator
from typing import Mapping
from typing import Optional
from typing import TypeVar
from typing import cast

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_core.keys.core import NameKey
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Types and Constants
# ============================================================================

_C = TypeVar('_C')

# ============================================================================
# Public API
# ============================================================================


def context_builder(
    key: str,
    bindings: Optional[Mapping[str, object]] = None,
) -> 'ContextBuilder':
    """Create a context builder with optional default bindings."""
    return ContextBuilder(key=key, bindings=bindings or {})


@attrs.frozen
class ContextBuilder:
    """Build and bind context objects into request scope."""

    key: str
    bindings: MapBackend[str, object] = attrs.field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize the context key after initialization."""
        normalized = normalize_non_empty_str(self.key, field='key')
        object.__setattr__(self, 'key', normalized)

    @contextmanager
    def scope(self, context: Optional[_C] = None) -> Iterator[Optional[_C]]:
        """Bind an optional context value for the lifetime of the scope."""
        merged = self.bindings.to_dict()
        if context is not None:
            merged[self.key] = context
        with ScopeManager.enter_scope(**merged):
            yield context

    def get(self) -> Optional[_C]:
        """Return the current scoped context value."""
        return cast(Optional[_C], ScopeManager.get_request_instance(NameKey(self.key)))

    def wrap(
        self,
        handler: Callable[..., object],
        *,
        context_factory: Optional[Callable[..., Optional[_C]]] = None,
    ) -> Callable[..., object]:
        """Wrap a handler so it runs inside the configured scope."""

        def _wrapped(*args: object, **kwargs: object) -> object:
            context = context_factory(*args, **kwargs) if context_factory else None
            with self.scope(context):
                return handler(*args, **kwargs)

        return _wrapped

    def wrap_async(
        self,
        handler: Callable[..., object],
        *,
        context_factory: Optional[Callable[..., Optional[_C]]] = None,
    ) -> Callable[..., object]:
        """Wrap an async handler so it runs inside the configured scope."""

        async def _wrapped(*args: object, **kwargs: object) -> object:
            context = context_factory(*args, **kwargs) if context_factory else None
            async_handler = cast(Callable[..., Awaitable[object]], handler)
            with self.scope(context):
                return await async_handler(*args, **kwargs)

        return _wrapped
