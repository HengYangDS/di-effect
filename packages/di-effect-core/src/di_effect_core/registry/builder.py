"""Registry builder helpers.

Responsibility: Provide fluent registry assembly.
Usage: Build and freeze registry instances.
Boundary: No injector resolution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable

from di_effect_core.keys.core import DepKey
from di_effect_core.registry.registry import Registry
from di_effect_core.registry.scope import Scope

# ============================================================================
# Exports
# ============================================================================

__all__ = ['RegistryBuilder']

# ============================================================================
# Public API
# ============================================================================


class RegistryBuilder:
    """Builder for assembling a registry before freezing."""

    def __init__(self) -> None:
        self._registry = Registry()

    def register(
        self,
        dep_key: DepKey,
        factory: Callable,
        scope: Scope = Scope.SINGLETON,
        override: bool = False,
    ) -> 'RegistryBuilder':
        self._registry.register(dep_key, factory, scope=scope, override=override)
        return self

    def alias(
        self,
        alias_key: DepKey,
        target_key: DepKey,
        override: bool = False,
    ) -> 'RegistryBuilder':
        self._registry.alias(alias_key, target_key, override=override)
        return self

    def build(self) -> Registry:
        return self._registry

    def freeze(self) -> Registry:
        return self._registry.freeze()
