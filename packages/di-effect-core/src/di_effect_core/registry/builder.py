"""Registry builder helpers.

Responsibility: Provide fluent registry assembly so call sites stay consistent.
Usage: Build and freeze registry instances.
Boundary: No injector resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

from di_effect_core.keys.core import DepKey
from di_effect_core.registry.core import Registry
from di_effect_core.registry.scope import Scope

# ============================================================================
# Public API
# ============================================================================


class RegistryBuilder:
    """Builder for assembling a registry before freezing."""

    def __init__(self) -> None:
        """Initialize an empty registry builder."""
        self._registry = Registry()

    def register(
        self,
        dep_key: DepKey,
        factory: Callable,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> "RegistryBuilder":
        """Register a dependency and return the builder for chaining."""
        self._registry.register(dep_key, factory, scope=scope, override=override)
        return self

    def alias(
        self,
        alias_key: DepKey,
        target_key: DepKey,
        override: bool = False,
    ) -> "RegistryBuilder":
        """Register an alias and return the builder for chaining."""
        self._registry.alias(alias_key, target_key, override=override)
        return self

    def build(self) -> Registry:
        """Return the built Registry instance."""
        return self._registry

    def freeze(self) -> Registry:
        """Return a frozen (immutable) Registry snapshot."""
        return self._registry.freeze()
