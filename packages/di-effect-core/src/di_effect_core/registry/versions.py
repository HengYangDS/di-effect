"""Immutable registry versions and retention bounds.

Responsibility: preserve version-local registrations and aliases for stable readers.
Usage: Registry publishes snapshots; ScopeManager holds its exact version.
Boundary: immutable read contracts only; Registry owns retention and mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import math

import attrs

from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.normalize import ensure_dep_key
from di_effect_core.registry.registration import Registration
from di_effect_core.runtime.maps.backend import MapBackend

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class RetentionPolicy:
    """Positive generation bound and optional monotonic age limit."""

    max_generations: int = 2
    ttl_seconds: float | None = None

    def __attrs_post_init__(self) -> None:
        """Reject invalid bounds before any registry state exists."""
        if type(self.max_generations) is not int:
            raise TypeError("Retention max_generations must be an integer")
        if self.max_generations < 1:
            raise ValueError("Retention max_generations must be positive")
        ttl = self.ttl_seconds
        if ttl is None:
            return
        if isinstance(ttl, bool) or not isinstance(ttl, (int, float)):
            raise TypeError("Retention ttl_seconds must be a number")
        if not math.isfinite(ttl) or ttl <= 0:
            raise ValueError("Retention ttl_seconds must be a positive finite number")


@attrs.frozen
class RegistryVersion:
    """Version-local persistent maps that remain valid while a reader holds them."""

    version: int
    entries: MapBackend[DepKey, Registration]
    aliases: MapBackend[DepKey, DepKey]
    created_at: float

    def resolve_alias(self, dep_key: DepKey) -> DepKey:
        """Resolve aliases exclusively within this immutable version."""
        key = ensure_dep_key(dep_key)
        seen: set[DepKey] = set()
        path: list[DepKey] = []
        while key in self.aliases:
            if key in seen:
                cycle = " -> ".join(str(item) for item in [*path, key])
                raise ContractError(f"Alias cycle detected: {cycle}")
            seen.add(key)
            path.append(key)
            key = self.aliases[key]
        return key

    def get(self, dep_key: DepKey, *, resolve_alias: bool = True) -> Registration | None:
        """Read a registration without consulting the latest mutable shell."""
        key = ensure_dep_key(dep_key)
        if resolve_alias:
            key = self.resolve_alias(key)
        return self.entries.get(key)

    def has(self, dep_key: DepKey, *, resolve_alias: bool = True) -> bool:
        """Return whether this version owns a registration for the key."""
        return self.get(dep_key, resolve_alias=resolve_alias) is not None

    def all_keys(self) -> list[DepKey]:
        """Return registered and alias keys from the same version."""
        return [*self.entries.keys(), *self.aliases.keys()]

    def snapshot_versions(self) -> dict[DepKey, int]:
        """Return dependency-local registration versions."""
        return {key: registration.version for key, registration in self.entries.items()}
