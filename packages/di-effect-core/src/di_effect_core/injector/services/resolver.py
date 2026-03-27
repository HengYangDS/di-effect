"""Resolver helpers for injector composition.

Responsibility: Provide resolution helpers bound to an injector context.
Usage: Used by Injector to resolve keys and dependency mappings.
Boundary: No registry mutation or plan execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union

import di_effect_core.injector.resolve_ops.resolve as resolve_ops
from di_effect_compat.map_backend import MapBackend
from di_effect_core.injector.config import ResolutionMetrics
from di_effect_core.injector.protocols import InjectorContext
from di_effect_core.injector.resolve_ops.factory import create_instance
from di_effect_core.keys.core import DepKey
from di_effect_core.registry.registration import Registration

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Resolver',
]

# ============================================================================
# Public API
# ============================================================================


class Resolver:
    """Resolution helpers bound to an injector context."""

    def __init__(self, ctx: InjectorContext) -> None:
        """Initialize resolution helpers.

        Args:
            ctx (InjectorContext): Injector context.
        """
        self._ctx = ctx

    def resolve(self, dep_key: DepKey) -> Any:
        """Resolve a dependency by key.

        Args:
            dep_key (DepKey): Input dep key.

        Returns:
            Any: Computed result.
        """
        return resolve_ops.resolve(self._ctx, dep_key)

    def resolve_with_metrics(self, dep_key: DepKey) -> Tuple[Any, ResolutionMetrics]:
        """Resolve a dependency and return metrics.

        Args:
            dep_key (DepKey): Input dep key.

        Returns:
            Tuple[Any, ResolutionMetrics]: Computed result.
        """
        return resolve_ops.resolve_with_metrics(self._ctx, dep_key)

    def resolve_all(
        self,
        dep: Union[Mapping[str, Any], MapBackend[str, Any]],
        overrides: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Resolve a dependency mapping with overrides.

        Args:
            dep (Union[Mapping[str, Any], MapBackend[str, Any]]): Input dep.
            overrides (Optional[Mapping[str, Any]]): Override values.

        Returns:
            Dict[str, Any]: Computed result.
        """
        return resolve_ops.resolve_all(self._ctx, dep, overrides)

    def resolve_dependency(self, dep_type: Any) -> Any:
        """Resolve a dependency descriptor.

        Args:
            dep_type (Any): Input dep type.

        Returns:
            Any: Computed result.
        """
        return resolve_ops.resolve_dependency(self._ctx, dep_type)

    def resolve_precompiled(self, key: DepKey, reg: Registration) -> Any:
        """Resolve a dependency using a precompiled registration.

        Args:
            key (DepKey): Lookup key.
            reg (Registration): Input reg.

        Returns:
            Any: Computed result.
        """
        return resolve_ops.resolve_precompiled(self._ctx, key, reg)

    def resolve_registered(
        self,
        key: DepKey,
        reg: Registration,
        *,
        stack: Tuple[DepKey, ...],
    ) -> Any:
        """Resolve a dependency from a registry entry.

        Args:
            key (DepKey): Lookup key.
            reg (Registration): Input reg.
            stack (Tuple[DepKey, ...]): Input stack.

        Returns:
            Any: Computed result.
        """
        return resolve_ops.resolve_registered(self._ctx, key, reg, stack=stack)

    def create_instance(self, key: DepKey, reg: Registration) -> Any:
        """Create an instance from a registration.

        Args:
            key (DepKey): Lookup key.
            reg (Registration): Input reg.

        Returns:
            Any: Computed result.
        """
        return create_instance(self._ctx, key, reg)
