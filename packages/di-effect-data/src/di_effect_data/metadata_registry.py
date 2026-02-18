"""Metadata registry parsing and defaults.

Responsibility: Define metadata registry parsing and defaults.
Usage: Use when evaluating or registering rules.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from pyrsistent import pmap
from pyrsistent.typing import PMap
from typing_extensions import Final

from di_effect_compat.attrs import frozen
from di_effect_compat.resources import files
from di_effect_compat.toml import tomllib
from di_effect_core.normalize.sequence import normalize_choice
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.sequence import normalize_str_sequence

if TYPE_CHECKING:
    from di_effect_core.policy.engine import PolicyEngine

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'LEVEL_ERROR',
    'LEVEL_WARNING',
    'ALLOW_ALL_METADATA_REGISTRY',
    'DEFAULT_METADATA_REGISTRY',
    'MetadataRegistry',
    'RegistryKey',
    'RegistryProfile',
    'is_valid_metadata_key',
    'load_policy_registry',
    'merge_metadata',
]

# ============================================================================
# Types and Constants
# ============================================================================

LEVEL_ERROR: Final[str] = 'error'
LEVEL_WARNING: Final[str] = 'warning'


_ALLOWED_SCOPES: Final[Tuple[str, ...]] = ('pipeline', 'step')
_ALLOWED_TYPES: Final[Tuple[str, ...]] = (
    'str',
    'int',
    'float',
    'bool',
    'dict',
    'list[str]',
    'enum',
)

_REGISTRY_PACKAGE: Final[str] = 'di_effect_data.policy'
_REGISTRY_FILE: Final[str] = 'registry.toml'

# ============================================================================
# Public API
# ============================================================================


@frozen
class RegistryKey:
    """Schema for a single policy metadata key."""

    key: str
    scope: str
    type: str
    purpose: str
    example: Any
    enum: Tuple[str, ...] = ()


@frozen
class RegistryProfile:
    """Validation profile with required keys."""

    name: str
    required: Tuple[str, ...] = ()


@frozen
class MetadataRegistry:
    """Policy registry loaded from TOML."""

    version: str
    keys: Mapping[str, RegistryKey]
    profiles: Mapping[str, RegistryProfile]
    allow_all: bool = False

    def get_key(self, key: str) -> Optional[RegistryKey]:
        return self.keys.get(key)

    def get_profile(self, name: str) -> Optional[RegistryProfile]:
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
        mapping = _ensure_mapping(data, 'policy registry must be a mapping')
        version = _parse_version(mapping)
        profiles = _parse_profiles(mapping)
        keys = _parse_keys(mapping)
        _validate_profile_requirements(profiles, keys)
        return cls(version=version, keys=keys, profiles=profiles, allow_all=allow_all)

    @classmethod
    def allow_all_registry(cls) -> 'MetadataRegistry':
        return cls(version='0', keys={}, profiles={}, allow_all=True)


def is_valid_metadata_key(key: str) -> bool:
    """Return True if the key is dot-separated and lower-case."""
    if not key or not isinstance(key, str):
        return False
    if key != key.lower():
        return False
    if '.' not in key:
        return False
    if key.startswith('.') or key.endswith('.'):
        return False
    parts = key.split('.')
    return all(parts)


def load_policy_registry(path: Optional[str] = None) -> MetadataRegistry:
    """Load policy registry from TOML."""
    if path:
        with open(path, 'rb') as handle:
            data = tomllib.load(handle)
    else:
        with files(_REGISTRY_PACKAGE).joinpath(_REGISTRY_FILE).open('rb') as handle:
            data = tomllib.load(handle)
    return MetadataRegistry.from_mapping(data)


def merge_metadata(
    pipeline_meta: Optional[Mapping[str, object]],
    step_meta: Optional[Mapping[str, object]],
    defaults: Optional[Mapping[str, object]] = None,
) -> PMap[str, object]:
    """Merge metadata with step overrides and optional defaults."""
    merged = {}
    if defaults:
        merged.update(defaults)
    if pipeline_meta:
        merged.update(pipeline_meta)
    if step_meta:
        merged.update(step_meta)
    return pmap(merged)


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_mapping(value: object, message: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise TypeError(message)
    return value


def _ensure_sequence(value: object, message: str) -> Sequence[object]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise TypeError(message)
    return value


def _parse_version(data: Mapping[str, object]) -> str:
    return normalize_non_empty_str(data.get('version'), field='policy registry version')


def _normalize_scope(scope: object, key: str) -> str:
    return normalize_choice(
        scope,
        field=f"policy registry key '{key}' scope",
        allowed=_ALLOWED_SCOPES,
        missing_message=f"policy registry key '{key}' must include a scope",
        invalid_message=f"policy registry key '{key}' has invalid scope '{{value}}'",
    )


def _normalize_type(type_name: object, key: str) -> str:
    return normalize_choice(
        type_name,
        field=f"policy registry key '{key}' type",
        allowed=_ALLOWED_TYPES,
        missing_message=f"policy registry key '{key}' must include a type",
        invalid_message=f"policy registry key '{key}' has invalid type '{{value}}'",
    )


def _normalize_enum(enum_values: object, type_name: str, key: str) -> Tuple[str, ...]:
    if type_name != 'enum':
        if enum_values:
            raise ValueError(f"policy registry key '{key}' should not define enum values")
        return ()
    values = normalize_str_sequence(
        _ensure_sequence(enum_values, f"policy registry key '{key}' enum must be a list"),
        field=f"policy registry key '{key}' enum value",
    )
    if not values:
        raise ValueError(f"policy registry key '{key}' enum values cannot be empty")
    return values


def _parse_profiles(data: Mapping[str, object]) -> Dict[str, RegistryProfile]:
    raw_profiles = _ensure_mapping(
        data.get('profiles', {}), 'policy registry profiles must be a mapping'
    )
    profiles: Dict[str, RegistryProfile] = {}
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
        profiles[profile_name] = RegistryProfile(name=profile_name, required=required_keys)
    return profiles


def _parse_keys(data: Mapping[str, object]) -> Dict[str, RegistryKey]:
    raw_keys = _ensure_sequence(data.get('keys'), 'policy registry keys must be a list')
    keys: Dict[str, RegistryKey] = {}
    for entry in raw_keys:
        entry_map = _ensure_mapping(entry, 'policy registry key entries must be mappings')
        key = entry_map.get('key')
        scope = entry_map.get('scope')
        type_name = entry_map.get('type')
        purpose = entry_map.get('purpose')
        example = entry_map.get('example')
        enum_values = entry_map.get('enum', ())

        key = normalize_non_empty_str(key, field='policy registry key')
        if not is_valid_metadata_key(key):
            raise ValueError(f"policy registry key '{key}' is not lower-case and dot-separated")
        if key in keys:
            raise ValueError(f"policy registry key '{key}' is duplicated")

        scope = _normalize_scope(scope, key)
        type_name = _normalize_type(type_name, key)

        purpose = normalize_non_empty_str(
            purpose,
            field=f"policy registry key '{key}' purpose",
        )

        enum_tuple = _normalize_enum(enum_values, type_name, key)
        keys[key] = RegistryKey(
            key=key,
            scope=scope,
            type=type_name,
            purpose=purpose,
            example=example,
            enum=enum_tuple,
        )
    return keys


def _validate_profile_requirements(
    profiles: Mapping[str, RegistryProfile],
    keys: Mapping[str, RegistryKey],
) -> None:
    for profile in profiles.values():
        for required_key in profile.required:
            if required_key not in keys:
                raise ValueError(f"profile '{profile.name}' requires unknown key '{required_key}'")


# ============================================================================
# Module State
# ============================================================================

DEFAULT_METADATA_REGISTRY = load_policy_registry()
ALLOW_ALL_METADATA_REGISTRY = MetadataRegistry.allow_all_registry()
