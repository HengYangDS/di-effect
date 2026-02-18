"""Scope context builder helpers.

Responsibility: Provide ContextBuilder utilities.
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

from pyrsistent import pmap
from pyrsistent.typing import PMap

from di_effect_compat import attrs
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
    """Create a ContextBuilder with optional bindings."""
    return ContextBuilder(key=key, bindings=bindings or {})


@attrs.frozen
class ContextBuilder:
    """Build and bind context objects into request scope."""

    key: str
    bindings: PMap[str, object] = attrs.field(factory=pmap, converter=to_pmap)

    def __attrs_post_init__(self) -> None:
        normalized = normalize_non_empty_str(self.key, field='key')
        object.__setattr__(self, 'key', normalized)

    @contextmanager
    def scope(self, context: Optional[C] = None) -> Iterator[Optional[C]]:
        merged = dict(self.bindings)
        if context is not None:
            merged[self.key] = context
        with ScopeManager.enter_scope(**merged):
            yield context

    def get(self) -> Optional[C]:
        return ScopeManager.get_request_instance(NameKey(self.key))

    def wrap(
        self,
        handler: Callable[..., Any],
        *,
        context_factory: Optional[Callable[..., Optional[C]]] = None,
    ) -> Callable[..., Any]:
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
        async def _wrapped(*args: Any, **kwargs: Any) -> Any:
            context = context_factory(*args, **kwargs) if context_factory else None
            with self.scope(context):
                return await handler(*args, **kwargs)

        return _wrapped
