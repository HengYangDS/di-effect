"""Metadata registry catalog.

Responsibility: define the registry aggregate and normalize registry mappings into canonical state.
Usage: construct registries from mappings or use default registries from sibling `defaults`.
Boundary: packaged-file loading lives in sibling `defaults`; this module owns in-memory catalog shape.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.sequence import normalize_choice
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.metadata.registry.definitions.keys import RegistryKey
from di_effect_data.metadata.registry.definitions.keys import is_valid_metadata_key
from di_effect_data.metadata.registry.definitions.profiles import RegistryRequirements
from di_effect_data.metadata.registry.definitions.scope_types import ALLOWED_METADATA_SCOPES
from di_effect_data.metadata.registry.definitions.scope_types import ALLOWED_METADATA_TYPES

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_core.policy.engine import PolicyEngine

# ============================================================================
# Public API
# ============================================================================


@frozen
class MetadataRegistry:
    """Policy registry loaded from TOML."""

    version: str
    keys: Mapping[str, RegistryKey]
    profiles: Mapping[str, RegistryRequirements]
    allow_all: bool = False

    def get_key(self, key: str) -> Optional[RegistryKey]:
        """Return a registry key by name."""
        return self.keys.get(key)

    def get_profile(self, name: str) -> Optional[RegistryRequirements]:
        """Return a registry profile by name."""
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
        """Validate metadata against the registry."""
        from di_effect_data.metadata.validation.workflow import validate_metadata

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
        """Build a registry from a mapping payload."""
        version, profiles, keys = _parse_registry_mapping(data)
        return cls(version=version, keys=keys, profiles=profiles, allow_all=allow_all)

    @classmethod
    def allow_all_registry(cls) -> 'MetadataRegistry':
        """Return a registry that accepts all metadata keys."""
        return cls(version='0', keys={}, profiles={}, allow_all=True)


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_registry_mapping(
    data: Mapping[str, object],
) -> Tuple[str, Dict[str, RegistryRequirements], Dict[str, RegistryKey]]:
    """Parse one registry mapping into the canonical catalog state."""
    mapping = _ensure_mapping(data, 'policy registry must be a mapping')
    version = _parse_version(mapping)
    profiles = _parse_profiles(mapping)
    keys = _parse_keys(mapping)
    _validate_profile_requirements(profiles, keys)
    return version, profiles, keys


def _ensure_mapping(value: object, message: str) -> Mapping[str, object]:
    """Ensure one value is a mapping."""
    if not isinstance(value, Mapping):
        raise TypeError(message)
    return cast(Mapping[str, object], value)


def _ensure_sequence(value: object, message: str) -> Sequence[object]:
    """Ensure one value is a non-string sequence."""
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise TypeError(message)
    return value


def _parse_version(data: Mapping[str, object]) -> str:
    """Return the normalized registry version string."""
    return normalize_non_empty_str(data.get('version'), field='policy registry version')


def _normalize_scope(scope: object, key: str) -> str:
    """Return one normalized registry scope."""
    return normalize_choice(
        scope,
        field=f"policy registry key '{key}' scope",
        allowed=ALLOWED_METADATA_SCOPES,
        missing_message=f"policy registry key '{key}' must include a scope",
        invalid_message=(f"policy registry key '{key}' has invalid scope '{{value}}'"),
    )


def _normalize_type(type_name: object, key: str) -> str:
    """Return one normalized registry value type."""
    return normalize_choice(
        type_name,
        field=f"policy registry key '{key}' type",
        allowed=ALLOWED_METADATA_TYPES,
        missing_message=f"policy registry key '{key}' must include a type",
        invalid_message=(f"policy registry key '{key}' has invalid type '{{value}}'"),
    )


def _normalize_enum(enum_values: object, type_name: str, key: str) -> Tuple[str, ...]:
    """Return normalized enum values for one registry key."""
    if type_name != 'enum':
        if enum_values:
            message = f"policy registry key '{key}' should not define enum values"
            raise ValueError(message)
        return ()
    values = normalize_str_sequence(
        _ensure_sequence(enum_values, f"policy registry key '{key}' enum must be a list"),
        field=f"policy registry key '{key}' enum value",
    )
    if not values:
        message = f"policy registry key '{key}' enum values cannot be empty"
        raise ValueError(message)
    return values


def _parse_profiles(data: Mapping[str, object]) -> Dict[str, RegistryRequirements]:
    """Parse named registry profiles."""
    raw_profiles = _ensure_mapping(
        data.get('profiles', {}), 'policy registry profiles must be a mapping'
    )
    profiles: Dict[str, RegistryRequirements] = {}
    for name, payload in raw_profiles.items():
        profile_name = normalize_non_empty_str(name, field='policy registry profile name')
        payload_map = _ensure_mapping(
            payload, f"policy registry profile '{profile_name}' must be a mapping"
        )
        required = _ensure_sequence(
            payload_map.get('required', []),
            f"policy registry profile '{profile_name}' required must be a list",
        )
        required_keys = normalize_str_sequence(
            required,
            field=f"policy registry profile '{profile_name}' required key",
        )
        profiles[profile_name] = RegistryRequirements(name=profile_name, required=required_keys)
    return profiles


def _parse_keys(data: Mapping[str, object]) -> Dict[str, RegistryKey]:
    """Parse registered metadata-key definitions."""
    raw_keys = _ensure_sequence(data.get('keys'), 'policy registry keys must be a list')
    keys: Dict[str, RegistryKey] = {}
    for entry in raw_keys:
        entry_map = _ensure_mapping(entry, 'policy registry key entries must be mappings')
        key = normalize_non_empty_str(entry_map.get('key'), field='policy registry key')
        if not is_valid_metadata_key(key):
            message = f"policy registry key '{key}' is not lower-case and dot-separated"
            raise ValueError(message)
        if key in keys:
            message = f"policy registry key '{key}' is duplicated"
            raise ValueError(message)

        scope = _normalize_scope(entry_map.get('scope'), key)
        type_name = _normalize_type(entry_map.get('type'), key)
        purpose = normalize_non_empty_str(
            entry_map.get('purpose'),
            field=f"policy registry key '{key}' purpose",
        )
        enum_tuple = _normalize_enum(entry_map.get('enum', ()), type_name, key)
        keys[key] = RegistryKey(
            key=key,
            scope=scope,
            type=type_name,
            purpose=purpose,
            example=entry_map.get('example'),
            enum=enum_tuple,
        )
    return keys


def _validate_profile_requirements(
    profiles: Mapping[str, RegistryRequirements],
    keys: Mapping[str, RegistryKey],
) -> None:
    """Ensure each profile references known registry keys."""
    for profile in profiles.values():
        for required_key in profile.required:
            if required_key not in keys:
                message = f"profile '{profile.name}' requires unknown key '{required_key}'"
                raise ValueError(message)
