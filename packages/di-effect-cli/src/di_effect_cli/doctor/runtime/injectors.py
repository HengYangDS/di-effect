"""Doctor injector loading.

Responsibility: Load the injector a doctor command inspects.
Usage: Use to resolve an injector factory given as ``module:attribute``.
Boundary: Does not inspect or mutate the injector.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import Protocol
from typing import runtime_checkable

from di_effect_core.injector.variants.core import Injector

# ============================================================================
# Public API
# ============================================================================


def load_injector(factory: str | None) -> "_InjectorLike":
    """Load an injector instance from a factory reference."""
    if not factory:
        return Injector()
    module_name, sep, attr = factory.partition(":")
    if not sep or not module_name or not attr:
        raise ValueError("factory must be in module:attribute format")
    module = importlib.import_module(module_name)
    target = getattr(module, attr, None)
    if not callable(target):
        raise TypeError("factory must be callable")
    injector = target()
    if not isinstance(injector, _InjectorLike):
        raise TypeError("factory must return an injector-like instance")
    return injector


# ============================================================================
# Private Helpers
# ============================================================================


@runtime_checkable
class _InjectorLike(Protocol):
    """Runtime-checkable injector contract required by doctor commands."""

    def diagnostics(self) -> dict:
        """Return injector diagnostics."""
        ...

    @property
    def dependency_graph(self) -> object:
        """Return the dependency graph facade."""
        ...

    def plan_cache_prune(self, *, strict: bool | None = None) -> dict:
        """Prune plan cache entries."""
        ...

    def plan_cache_snapshot(self) -> dict:
        """Return the plan cache snapshot."""
        ...
