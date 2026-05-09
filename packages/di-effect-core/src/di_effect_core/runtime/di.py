"""DI DSL helpers for composition and explicit injector binding.

Responsibility: Provide ergonomic helpers for DI and computations so call sites stay consistent.
Usage: Use in user code to annotate dependencies and bind an Injector explicitly.
Boundary: No implicit injector state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Optional
from typing import overload

from typing_extensions import Protocol

from di_effect_core.computation.core import Computation
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.scope import Scope
from di_effect_core.result.base import Result

# ============================================================================
# Definition Support
# ============================================================================


class _InjectorLike(Protocol):
    def register(
        self,
        dep_key: Optional[DepKey] = None,
        factory: Optional[Callable[[], object]] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> object:
        """Register a dependency or return a registration decorator."""
        ...

    def register_cached(
        self,
        dep_key: object,
        factory: Callable[[], object],
        *,
        cache_key: Optional[Callable[[], object]] = None,
        override: bool = False,
    ) -> object:
        """Register a dependency with global cache reuse."""
        ...

    def run(self, computation: object, **overrides: object) -> object:
        """Run a computation with dependency resolution."""
        ...

    def resolve(self, dep_key: object) -> object:
        """Resolve a dependency by key."""
        ...

    def alias(self, alias_key: object, target_key: object, *, override: bool = False) -> None:
        """Register an alias from one key to another."""
        ...


# ============================================================================
# Public API
# ============================================================================


class DiContext:
    """Bound DI facade with an explicit Injector."""

    __slots__ = ('_injector',)

    def __init__(self, injector: _InjectorLike) -> None:
        """Initialize a DI context bound to an injector."""
        self._injector = injector

    @property
    def injector(self) -> _InjectorLike:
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
    ) -> Callable[[type], DepKey]:
        """Return a decorator that registers the decorated class."""

    @overload
    def register(
        self,
        dep_key: DepKey,
        factory: Optional[Callable[[], object]] = ...,
        *,
        scope: Scope = ...,
        override: bool = ...,
    ) -> DepKey:
        """Register a dependency directly and return its key."""

    def register(
        self,
        dep_key: Optional[DepKey] = None,
        factory: Optional[Callable[[], object]] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> object:
        """Register a dependency or use as a class decorator."""
        return self._injector.register(
            dep_key,
            factory,
            scope=scope,
            override=override,
        )

    def register_cached(
        self,
        dep_key: object,
        factory: Callable[[], object],
        *,
        cache_key: Optional[Callable[[], object]] = None,
        override: bool = False,
    ) -> object:
        """Register a dependency with global cache reuse."""
        return self._injector.register_cached(
            dep_key,
            factory,
            cache_key=cache_key,
            override=override,
        )

    def run(self, computation: object, **overrides: object) -> object:
        """Run a computation with dependency resolution."""
        return self._injector.run(computation, **overrides)

    def resolve(self, dep_key: object) -> object:
        """Resolve a dependency by key."""
        return self._injector.resolve(dep_key)

    def alias(self, alias_key: object, target_key: object, *, override: bool = False) -> None:
        """Register an alias from one key to another."""
        self._injector.alias(alias_key, target_key, override=override)

    def injectable(self, fn: Callable[..., Result[Exception, object]]) -> Computation:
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

    def use(self, injector: _InjectorLike) -> DiContext:
        """Bind to an Injector and return a context facade."""
        return DiContext(injector)

    def injectable(self, fn: Callable[..., Result[Exception, object]]) -> Computation:
        """Wrap a callable in a Computation."""
        return Computation.from_function(fn)

    def pure(self, fn: Callable[..., object]) -> Computation:
        """Wrap a pure callable in a Computation."""
        return Computation.from_pure(fn)


# ============================================================================
# Module State
# ============================================================================

di = _DI()
