"""DI DSL helpers for composition and explicit injector binding.

Responsibility: Provide ergonomic helpers for DI and computations so call sites stay consistent.
Usage: Use in user code to annotate dependencies and bind an Injector explicitly.
Boundary: No implicit injector state.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from typing import TYPE_CHECKING
from typing import overload

from attrs import frozen

from di_effect_core.computation.core import Computation
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import DepKeyInput
from di_effect_core.registry.scope import Scope

if TYPE_CHECKING:
    from collections.abc import Callable

    from di_effect_core.injector.variants.core import Injector
    from di_effect_core.registry.registration import ClassRegistration
    from di_effect_core.result.base import Result

# ============================================================================
# Public API
# ============================================================================


@frozen
class DiContext:
    """Bound DI facade with an explicit Injector."""

    _injector: Injector

    @property
    def injector(self) -> Injector:
        """Return the bound Injector instance."""
        return self._injector

    @overload
    def register(
        self,
        dep_key: None = ...,
        factory: None = ...,
        *,
        scope: Scope = ...,
        override: bool = ...,
    ) -> ClassRegistration:
        """Return a decorator that registers the decorated class."""

    @overload
    def register[K: DepKeyInput](
        self,
        dep_key: K,
        factory: Callable[..., object] | None = ...,
        *,
        scope: Scope = ...,
        override: bool = ...,
    ) -> K:
        """Register a dependency directly and preserve its input identity."""

    def register(
        self,
        dep_key: DepKeyInput | None = None,
        factory: Callable[..., object] | None = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> DepKeyInput | ClassRegistration:
        """Register a dependency or use as a class decorator."""
        if dep_key is None:
            return self._injector.register(scope=scope, override=override)
        return self._injector.register(
            dep_key,
            factory,
            scope=scope,
            override=override,
        )

    def register_cached(
        self,
        dep_key: DepKeyInput,
        factory: Callable[[], object],
        *,
        cache_key: Callable[[], object] | None = None,
        override: bool = False,
    ) -> DepKey:
        """Register a dependency with global cache reuse."""
        return self._injector.register_cached(
            dep_key,
            factory,
            cache_key=cache_key,
            override=override,
        )

    def run(self, computation: Computation | Callable[..., object], **overrides: object) -> Result:
        """Run a computation with dependency resolution."""
        return self._injector.run(computation, **overrides)

    def resolve(self, dep_key: DepKeyInput) -> object:
        """Resolve a dependency by key."""
        return self._injector.resolve(dep_key)

    def alias(
        self, alias_key: DepKeyInput, target_key: DepKeyInput, *, override: bool = False
    ) -> None:
        """Register an alias from one key to another."""
        self._injector.alias(alias_key, target_key, override=override)

    def injectable[E, T](
        self, fn: Callable[..., Result[E, T]]
    ) -> Computation[dict[str, object], E, T]:
        """Wrap a callable in a Computation."""
        return Computation.from_function(fn)

    def pure(self, fn: Callable[..., object]) -> Computation:
        """Wrap a pure callable in a Computation."""
        return Computation.from_pure(fn)


# ============================================================================
# Private Helpers
# ============================================================================


class _DI:
    """Lightweight DSL facade."""

    __slots__ = ()

    def use(self, injector: Injector) -> DiContext:
        """Bind to an Injector and return a context facade."""
        return DiContext(injector)

    def injectable[E, T](
        self, fn: Callable[..., Result[E, T]]
    ) -> Computation[dict[str, object], E, T]:
        """Wrap a callable in a Computation."""
        return Computation.from_function(fn)

    def pure(self, fn: Callable[..., object]) -> Computation:
        """Wrap a pure callable in a Computation."""
        return Computation.from_pure(fn)


# ============================================================================
# Module State
# ============================================================================

di = _DI()
