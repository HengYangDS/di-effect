"""Metadata registry model and behavior.

Responsibility: Provide accessors and validation entrypoints for metadata registries.
Usage: Construct registries from mappings or use defaults.
Boundary: IO is handled in loader modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Mapping
from typing import Optional

from di_effect_compat.attrs import frozen
from di_effect_data.metadata_registry.models import RegistryKey
from di_effect_data.metadata_registry.models import RegistryProfile
from di_effect_data.metadata_registry.parsing import _parse_registry_mapping

if TYPE_CHECKING:
    from di_effect_core.policy.engine import PolicyEngine

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MetadataRegistry',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class MetadataRegistry:
    """Policy registry loaded from TOML."""

    version: str
    keys: Mapping[str, RegistryKey]
    profiles: Mapping[str, RegistryProfile]
    allow_all: bool = False

    def get_key(self, key: str) -> Optional[RegistryKey]:
        """Return a registry key by name.

        Args:
            key: Registry key name.

        Returns:
            Registry key or `None` if missing.
        """
        return self.keys.get(key)

    def get_profile(self, name: str) -> Optional[RegistryProfile]:
        """Return a registry profile by name.

        Args:
            name: Registry profile name.

        Returns:
            Registry profile or `None` if missing.
        """
        return self.profiles.get(name)

    def validate(
        self,
        metadata: Optional[Mapping[object, object]],
        *,
        strict: bool = False,
        scope: Optional[str] = None,
        profile: Optional[str] = None,
        policy_engine: Optional['PolicyEngine'] = None,
    ) -> list:
        """Validate metadata against the registry.

        Args:
            metadata: Metadata mapping to validate.
            strict: Whether to treat warnings as errors.
            scope: Optional validation scope.
            profile: Optional profile name.
            policy_engine: Optional policy engine for rule evaluation.

        Returns:
            List of validation issues.
        """
        from di_effect_data.metadata_validation import validate_metadata

        return validate_metadata(
            metadata,
            registry=self,
            strict=strict,
            scope=scope,
            profile=profile,
            policy_engine=policy_engine,
        )

    @classmethod
    def from_mapping(
        cls, data: Mapping[str, object], *, allow_all: bool = False
    ) -> 'MetadataRegistry':
        """Build a registry from a mapping payload.

        Args:
            data: Registry mapping payload.
            allow_all: Whether to allow all metadata keys.

        Returns:
            Parsed metadata registry.
        """
        version, profiles, keys = _parse_registry_mapping(data)
        return cls(version=version, keys=keys, profiles=profiles, allow_all=allow_all)

    @classmethod
    def allow_all_registry(cls) -> 'MetadataRegistry':
        """Return a registry that accepts all metadata keys."""
        return cls(version='0', keys={}, profiles={}, allow_all=True)
