"""Scope context builder helpers.

Responsibility: Provide ContextBuilder utilities so call sites stay consistent.
Usage: Wrap handlers with scoped context injection.
Boundary: No injector resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Awaitable
from collections.abc import Callable
from collections.abc import Generator
from collections.abc import Mapping
from contextlib import contextmanager
from typing import cast

import attrs

from di_effect_core.keys.core import NameKey
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import map_backend
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Public API
# ============================================================================


def context_builder(
    key: str,
    bindings: Mapping[str, object] | None = None,
) -> "ContextBuilder":
    """Create a context builder with optional default bindings."""
    return ContextBuilder(key=key, bindings=bindings or {})


@attrs.frozen
class ContextBuilder:
    """Build and bind context objects into request scope."""

    key: str
    bindings: "MapBackend" = attrs.field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize the context key after initialization."""
        normalized = normalize_non_empty_str(self.key, field="key")
        object.__setattr__(self, "key", normalized)

    @contextmanager
    def scope[C](self, context: C | None = None) -> Generator[C | None, None, None]:
        """Bind an optional context value for the lifetime of the scope."""
        merged = self.bindings.to_dict()
        if context is not None:
            merged[self.key] = context
        with ScopeManager.enter_scope(**merged):
            yield context

    def get[C](self) -> C | None:
        """Return the current scoped context value."""
        return cast("C | None", ScopeManager.get_request_instance(NameKey(self.key)))

    def wrap[**P, R](
        self,
        handler: Callable[P, R],
        *,
        context_factory: Callable[..., object] | None = None,
    ) -> Callable[P, R]:
        """Wrap a handler so it runs inside the configured scope."""

        def _wrapped(*args: P.args, **kwargs: P.kwargs) -> R:
            context = context_factory(*args, **kwargs) if context_factory else None
            with self.scope(context):
                return handler(*args, **kwargs)

        return _wrapped

    def wrap_async[**P, R](
        self,
        handler: Callable[P, Awaitable[R]],
        *,
        context_factory: Callable[..., object] | None = None,
    ) -> Callable[P, Awaitable[R]]:
        """Wrap an async handler so it runs inside the configured scope."""

        async def _wrapped(*args: P.args, **kwargs: P.kwargs) -> R:
            context = context_factory(*args, **kwargs) if context_factory else None
            with self.scope(context):
                return await handler(*args, **kwargs)

        return _wrapped
