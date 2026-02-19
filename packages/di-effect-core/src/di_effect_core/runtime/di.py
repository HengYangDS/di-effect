"""DI DSL helpers for composition and markers.

Responsibility: Provide ergonomic helpers for DI and computations so call sites stay consistent.
Usage: Use in user code to annotate dependencies.
Boundary: No injector execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Optional

from di_effect_core.computation.core import Computation
from di_effect_core.exceptions.contract import ContractError
from di_effect_core.registry.scope import Scope

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'di',
]

# ============================================================================
# Private Helpers
# ============================================================================


class _DI:
    """Lightweight DSL facade."""

    def __init__(self) -> None:
        self._default_injector = None

    def _set_default_if_none(self, injector) -> None:
        """Internal helper for set default if none."""
        if self._default_injector is None:
            self._default_injector = injector

    def use(self, injector):
        self._default_injector = injector
        return injector

    def reset(self) -> None:
        self._default_injector = None

    def injector(self):
        if self._default_injector is None:
            raise ContractError('Default injector not set. Call di.use(Injector())')
        return self._default_injector

    def injectable(self, fn: Callable[..., Any]) -> Computation:
        return Computation.from_function(fn)

    def pure(self, fn: Callable[..., Any]) -> Computation:
        return Computation.from_pure(fn)

    def value(self, fn: Callable[..., Any]) -> Computation:
        return self.pure(fn)

    def register(
        self,
        dep_type: Optional[Any] = None,
        factory: Optional[Callable[[], Any]] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ):
        if dep_type is None:

            def decorator(cls):
                return self.register(cls, factory=factory, scope=scope, override=override)

            return decorator

        injector = self.injector()
        return injector.register(dep_type, factory, scope=scope, override=override)

    def register_cached(
        self,
        dep_key: Any,
        factory: Callable[[], Any],
        *,
        cache_key: Optional[Callable[[], Any]] = None,
        override: bool = False,
    ):
        injector = self.injector()
        return injector.register_cached(dep_key, factory, cache_key=cache_key, override=override)

    def run(self, computation: Any, **overrides: Any):
        return self.injector().run(computation, **overrides)

    def resolve(self, dep_key: Any):
        return self.injector().resolve(dep_key)

    def alias(self, alias_key: Any, target_key: Any, *, override: bool = False):
        return self.injector().alias(alias_key, target_key, override=override)


# ============================================================================
# Module State
# ============================================================================

di = _DI()
