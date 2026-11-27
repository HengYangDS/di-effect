"""Resolver helpers for injector composition.

Responsibility: Provide resolution helpers bound to an injector context.
Usage: Used by Injector to resolve keys and dependency mappings.
Boundary: No registry mutation or plan execution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from typing import TYPE_CHECKING

from attrs import frozen

import di_effect_core.injector.resolve_ops.resolve as resolve_ops
from di_effect_core.injector.resolve_ops.factory import create_instance

if TYPE_CHECKING:
    from collections.abc import Mapping

    from di_effect_core.injector.protocols import InjectorContext
    from di_effect_core.injector.resolution_metrics import ResolutionMetrics
    from di_effect_core.keys.core import DepKey
    from di_effect_core.keys.core import DepKeyInput
    from di_effect_core.registry.registration import Registration
    from di_effect_core.runtime.maps.backend import MapBackend

# ============================================================================
# Public API
# ============================================================================


@frozen
class Resolver:
    """Resolution helpers bound to an injector context."""

    _ctx: InjectorContext

    def resolve(self, dep_key: DepKeyInput) -> object:
        """Resolve a dependency by key."""
        return resolve_ops.resolve(self._ctx, dep_key)

    def resolve_with_metrics(self, dep_key: DepKeyInput) -> tuple[object, ResolutionMetrics]:
        """Resolve a dependency and return metrics."""
        return resolve_ops.resolve_with_metrics(self._ctx, dep_key)

    def resolve_all(
        self,
        dep: Mapping[str, object] | MapBackend,
        overrides: Mapping[str, object] | None = None,
    ) -> dict[str, object]:
        """Resolve a dependency mapping with overrides."""
        return resolve_ops.resolve_all(self._ctx, dep, overrides)

    def resolve_dependency(self, dep_type: object) -> object:
        """Resolve a dependency descriptor."""
        return resolve_ops.resolve_dependency(self._ctx, dep_type)

    def resolve_precompiled(self, key: DepKey, reg: Registration) -> object:
        """Resolve a dependency using a precompiled registration."""
        return resolve_ops.resolve_precompiled(self._ctx, key, reg)

    def resolve_registered(
        self,
        key: DepKey,
        reg: Registration,
        *,
        stack: tuple[DepKey, ...],
    ) -> object:
        """Resolve a dependency from a registry entry."""
        return resolve_ops.resolve_registered(self._ctx, key, reg, stack=stack)

    def create_instance(self, key: DepKey, reg: Registration) -> object:
        """Create an instance from a registration."""
        return create_instance(self._ctx, key, reg)
