"""DI DSL helpers for composition and explicit injector binding.

Responsibility: Provide ergonomic helpers for DI and computations so call sites stay consistent.
Usage: Use in user code to annotate dependencies and bind an Injector explicitly.
Boundary: No implicit injector state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import Optional
from typing import Type
from typing import overload

from di_effect_core.computation.core import Computation
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.scope import Scope

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DiContext',
    'di',
]

# ============================================================================
# Types and Constants
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.injector.core import Injector

    InjectorLike = Injector
else:
    InjectorLike = Any

# ============================================================================
# Public API
# ============================================================================


class DiContext:
    """Bound DI facade with an explicit Injector."""

    __slots__ = ('_injector',)

    def __init__(self, injector: InjectorLike) -> None:
        """Initialize a DI context bound to an injector.

        Args:
            injector: Injector instance to bind.
        """
        self._injector = injector

    @property
    def injector(self) -> InjectorLike:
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
    ) -> Callable[[Type[Any]], DepKey]:
        """Return a decorator that registers the decorated class.

        Args:
            dep_key (None): Placeholder for decorator usage.
            factory (None): Placeholder for decorator usage.
            scope (Scope): Scope for the registration.
            override (bool): Whether to override existing registration.

        Returns:
            Callable[[Type[Any]], DepKey]: Decorator that registers the class.
        """

    @overload
    def register(
        self,
        dep_key: DepKey,
        factory: Optional[Callable[[], Any]] = ...,
        *,
        scope: Scope = ...,
        override: bool = ...,
    ) -> DepKey:
        """Register a dependency directly and return its key.

        Args:
            dep_key (DepKey): Dependency key or type.
            factory (Optional[Callable[[], Any]]): Optional factory for name-based registration.
            scope (Scope): Scope for the registration.
            override (bool): Whether to override existing registration.

        Returns:
            DepKey: Registered dependency key.
        """

    def register(
        self,
        dep_key: Optional[DepKey] = None,
        factory: Optional[Callable[[], Any]] = None,
        *,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ):
        """Register a dependency or use as a class decorator.

        Args:
            dep_key: Dependency key or type.
            factory: Optional factory for name-based registration.
            scope: Scope for the registration.
            override: Whether to override existing registration.

        Returns:
            Registration handle or decorator.
        """
        return self._injector.register(
            dep_key,  # type: ignore[arg-type]
            factory,  # type: ignore[arg-type]
            scope=scope,
            override=override,
        )

    def register_cached(
        self,
        dep_key: Any,
        factory: Callable[[], Any],
        *,
        cache_key: Optional[Callable[[], Any]] = None,
        override: bool = False,
    ) -> Any:
        """Register a dependency with global cache reuse.

        Args:
            dep_key: Dependency key or type.
            factory: Factory callable for creating instances.
            cache_key: Optional callable to extend cache key identity.
            override: Whether to override existing registration.

        Returns:
            Normalized dependency key.
        """
        return self._injector.register_cached(
            dep_key,
            factory,
            cache_key=cache_key,
            override=override,
        )

    def run(self, computation: Any, **overrides: Any) -> Any:
        """Run a computation with dependency resolution.

        Args:
            computation: Computation or callable to execute.
            **overrides: Dependency overrides.

        Returns:
            Computation result.
        """
        return self._injector.run(computation, **overrides)

    def resolve(self, dep_key: Any) -> Any:
        """Resolve a dependency by key.

        Args:
            dep_key: Dependency key or type.

        Returns:
            Resolved dependency instance.
        """
        return self._injector.resolve(dep_key)

    def alias(self, alias_key: Any, target_key: Any, *, override: bool = False) -> None:
        """Register an alias from one key to another.

        Args:
            alias_key: Alias dependency key.
            target_key: Target dependency key.
            override: Whether to override existing alias.
        """
        return self._injector.alias(alias_key, target_key, override=override)

    def injectable(self, fn: Callable[..., Any]) -> Computation:
        """Wrap a callable in a Computation.

        Args:
            fn: Callable to wrap.

        Returns:
            Computation wrapper.
        """
        return Computation.from_function(fn)

    def pure(self, fn: Callable[..., Any]) -> Computation:
        """Wrap a pure callable in a Computation.

        Args:
            fn: Callable to wrap.

        Returns:
            Computation wrapper.
        """
        return Computation.from_pure(fn)

    def value(self, fn: Callable[..., Any]) -> Computation:
        """Alias of pure() for readability.

        Args:
            fn: Callable to wrap.

        Returns:
            Computation wrapper.
        """
        return self.pure(fn)


# ============================================================================
# Private Helpers
# ============================================================================


class _DI:
    """Lightweight DSL facade."""

    __slots__ = ()

    def use(self, injector: InjectorLike) -> DiContext:
        """Bind to an Injector and return a context facade."""
        return DiContext(injector)

    def bind(self, injector: InjectorLike) -> DiContext:
        """Alias for use() to emphasize explicit binding."""
        return DiContext(injector)

    def injectable(self, fn: Callable[..., Any]) -> Computation:
        """Wrap a callable in a Computation.

        Args:
            fn: Callable to wrap.

        Returns:
            Computation wrapper.
        """
        return Computation.from_function(fn)

    def pure(self, fn: Callable[..., Any]) -> Computation:
        """Wrap a pure callable in a Computation.

        Args:
            fn: Callable to wrap.

        Returns:
            Computation wrapper.
        """
        return Computation.from_pure(fn)

    def value(self, fn: Callable[..., Any]) -> Computation:
        """Alias of pure() for readability.

        Args:
            fn: Callable to wrap.

        Returns:
            Computation wrapper.
        """
        return self.pure(fn)


# ============================================================================
# Module State
# ============================================================================

di = _DI()
