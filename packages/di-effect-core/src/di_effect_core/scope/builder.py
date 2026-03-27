"""Scope context builder helpers.

Responsibility: Provide ContextBuilder utilities so call sites stay consistent.
Usage: Wrap handlers with scoped context injection.
Boundary: No injector resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from contextlib import contextmanager
from typing import Any
from typing import Callable
from typing import Iterator
from typing import Mapping
from typing import Optional
from typing import TypeVar

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.collections.pmap import PMap
from di_effect_core.collections.pmap import pmap
from di_effect_core.collections.pmap import to_pmap
from di_effect_core.keys.core import NameKey
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ContextBuilder',
    'context_builder',
]

# ============================================================================
# Types and Constants
# ============================================================================

C = TypeVar('C')

# ============================================================================
# Public API
# ============================================================================


def context_builder(
    key: str,
    bindings: Optional[Mapping[str, object]] = None,
) -> 'ContextBuilder':
    """Create a ContextBuilder with optional bindings.

    Args:
        key: Key name for the context value.
        bindings: Optional default bindings to include.

    Returns:
        ContextBuilder configured with the provided settings.
    """
    return ContextBuilder(key=key, bindings=bindings or {})


@attrs.frozen
class ContextBuilder:
    """Build and bind context objects into request scope."""

    key: str
    bindings: PMap[str, object] = attrs.field(factory=pmap, converter=to_pmap)

    def __attrs_post_init__(self) -> None:
        """Normalize the context key after initialization."""
        normalized = normalize_non_empty_str(self.key, field='key')
        object.__setattr__(self, 'key', normalized)

    @contextmanager
    def scope(self, context: Optional[C] = None) -> Iterator[Optional[C]]:
        """Enter a scope with an optional context value.

        Args:
            context: Optional context value to bind.

        Yields:
            The provided context value.
        """
        merged = self.bindings.to_dict()
        if context is not None:
            merged[self.key] = context
        with ScopeManager.enter_scope(**merged):
            yield context

    def get(self) -> Optional[C]:
        """Return the current scoped context value."""
        return ScopeManager.get_request_instance(NameKey(self.key))

    def wrap(
        self,
        handler: Callable[..., Any],
        *,
        context_factory: Optional[Callable[..., Optional[C]]] = None,
    ) -> Callable[..., Any]:
        """Wrap a handler to run within a scope.

        Args:
            handler: Callable to wrap.
            context_factory: Optional factory for context values.

        Returns:
            Wrapped callable that manages scope entry/exit.
        """

        def _wrapped(*args: Any, **kwargs: Any) -> Any:
            context = context_factory(*args, **kwargs) if context_factory else None
            with self.scope(context):
                return handler(*args, **kwargs)

        return _wrapped

    def wrap_async(
        self,
        handler: Callable[..., Any],
        *,
        context_factory: Optional[Callable[..., Optional[C]]] = None,
    ) -> Callable[..., Any]:
        """Wrap an async handler to run within a scope.

        Args:
            handler: Async callable to wrap.
            context_factory: Optional factory for context values.

        Returns:
            Wrapped async callable that manages scope entry/exit.
        """

        async def _wrapped(*args: Any, **kwargs: Any) -> Any:
            context = context_factory(*args, **kwargs) if context_factory else None
            with self.scope(context):
                return await handler(*args, **kwargs)

        return _wrapped
