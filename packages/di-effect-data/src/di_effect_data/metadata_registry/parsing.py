"""Metadata registry parsing helpers.

Responsibility: Parse and validate registry mappings.
Usage: Use internal parsers when building MetadataRegistry.
Boundary: No IO or registry state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_core.normalize.sequence import normalize_choice
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.metadata_registry.constants import _ALLOWED_SCOPES
from di_effect_data.metadata_registry.constants import _ALLOWED_TYPES
from di_effect_data.metadata_registry.models import RegistryKey
from di_effect_data.metadata_registry.models import RegistryProfile

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'is_valid_metadata_key',
]

# ============================================================================
# Public API
# ============================================================================


def is_valid_metadata_key(key: str) -> bool:
    """Return `True` if the key is dot-separated and lower-case.

    Args:
        key (str): Metadata key to validate.

    Returns:
        bool: `True` when the key uses the expected lower-case dot notation.
    """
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


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_mapping(value: object, message: str) -> Mapping[str, object]:
    """Ensure a value is a mapping.

    Args:
        value (object): Value to validate.
        message (str): Error message raised when validation fails.

    Returns:
        Mapping[str, object]: Validated mapping value.

    Raises:
        TypeError: If `value` is not a mapping.
    """
    if not isinstance(value, Mapping):
        raise TypeError(message)
    return value


def _ensure_sequence(value: object, message: str) -> Sequence[object]:
    """Ensure a value is a non-string sequence.

    Args:
        value (object): Value to validate.
        message (str): Error message raised when validation fails.

    Returns:
        Sequence[object]: Validated sequence value.

    Raises:
        TypeError: If `value` is not a supported sequence.
    """
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise TypeError(message)
    return value


def _parse_version(data: Mapping[str, object]) -> str:
    """Parse registry version.

    Args:
        data (Mapping[str, object]): Registry mapping payload.

    Returns:
        str: Normalized registry version string.
    """
    return normalize_non_empty_str(data.get('version'), field='policy registry version')


def _normalize_scope(scope: object, key: str) -> str:
    """Normalize scope.

    Args:
        scope (object): Raw scope value from the registry payload.
        key (str): Metadata key currently being parsed.

    Returns:
        str: Normalized scope name.
    """
    return normalize_choice(
        scope,
        field="policy registry key '{0}' scope".format(key),
        allowed=_ALLOWED_SCOPES,
        missing_message="policy registry key '{0}' must include a scope".format(key),
        invalid_message=("policy registry key '{0}' has invalid scope '{{value}}'".format(key)),
    )


def _normalize_type(type_name: object, key: str) -> str:
    """Normalize type.

    Args:
        type_name (object): Raw type value from the registry payload.
        key (str): Metadata key currently being parsed.

    Returns:
        str: Normalized type name.
    """
    return normalize_choice(
        type_name,
        field="policy registry key '{0}' type".format(key),
        allowed=_ALLOWED_TYPES,
        missing_message="policy registry key '{0}' must include a type".format(key),
        invalid_message=("policy registry key '{0}' has invalid type '{{value}}'".format(key)),
    )


def _normalize_enum(enum_values: object, type_name: str, key: str) -> Tuple[str, ...]:
    """Normalize enum configuration.

    Args:
        enum_values (object): Raw enum values from the registry payload.
        type_name (str): Normalized type name for the key.
        key (str): Metadata key currently being parsed.

    Returns:
        Tuple[str, ...]: Normalized enum values.

    Raises:
        ValueError: If enum configuration is invalid for the key type.
    """
    if type_name != 'enum':
        if enum_values:
            message = "policy registry key '{0}' should not define enum values".format(key)
            raise ValueError(message)
        return ()
    values = normalize_str_sequence(
        _ensure_sequence(enum_values, "policy registry key '{0}' enum must be a list".format(key)),
        field="policy registry key '{0}' enum value".format(key),
    )
    if not values:
        message = "policy registry key '{0}' enum values cannot be empty".format(key)
        raise ValueError(message)
    return values


def _parse_profiles(data: Mapping[str, object]) -> Dict[str, RegistryProfile]:
    """Parse registry profiles.

    Args:
        data (Mapping[str, object]): Registry mapping payload.

    Returns:
        Dict[str, RegistryProfile]: Parsed registry profiles keyed by profile name.
    """
    raw_profiles = _ensure_mapping(
        data.get('profiles', {}), 'policy registry profiles must be a mapping'
    )
    profiles: Dict[str, RegistryProfile] = {}
    for name, payload in raw_profiles.items():
        profile_name = normalize_non_empty_str(name, field='policy registry profile name')
        payload_map = _ensure_mapping(
            payload, "policy registry profile '{0}' must be a mapping".format(profile_name)
        )
        required = _ensure_sequence(
            payload_map.get('required', []),
            "policy registry profile '{0}' required must be a list".format(profile_name),
        )
        required_keys = normalize_str_sequence(
            required,
            field="policy registry profile '{0}' required key".format(profile_name),
        )
        profiles[profile_name] = RegistryProfile(name=profile_name, required=required_keys)
    return profiles


def _parse_keys(data: Mapping[str, object]) -> Dict[str, RegistryKey]:
    """Parse registry keys.

    Args:
        data (Mapping[str, object]): Registry mapping payload.

    Returns:
        Dict[str, RegistryKey]: Parsed registry keys keyed by metadata key.

    Raises:
        ValueError: If key entries are invalid, duplicated, or inconsistent.
    """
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
            message = "policy registry key '{0}' is not lower-case and dot-separated".format(key)
            raise ValueError(message)
        if key in keys:
            message = "policy registry key '{0}' is duplicated".format(key)
            raise ValueError(message)

        scope = _normalize_scope(scope, key)
        type_name = _normalize_type(type_name, key)

        purpose = normalize_non_empty_str(
            purpose,
            field="policy registry key '{0}' purpose".format(key),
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
    """Validate profile requirements.

    Args:
        profiles (Mapping[str, RegistryProfile]): Parsed registry profiles.
        keys (Mapping[str, RegistryKey]): Parsed registry keys.

    Raises:
        ValueError: If a profile references an unknown key.
    """
    for profile in profiles.values():
        for required_key in profile.required:
            if required_key not in keys:
                message = "profile '{0}' requires unknown key '{1}'".format(
                    profile.name,
                    required_key,
                )
                raise ValueError(message)


def _parse_registry_mapping(
    data: Mapping[str, object],
) -> Tuple[str, Dict[str, RegistryProfile], Dict[str, RegistryKey]]:
    """Parse registry mapping.

    Args:
        data (Mapping[str, object]): Registry mapping payload.

    Returns:
        Tuple[str, Dict[str, RegistryProfile], Dict[str, RegistryKey]]: Parsed version, profiles, and keys.
    """
    mapping = _ensure_mapping(data, 'policy registry must be a mapping')
    version = _parse_version(mapping)
    profiles = _parse_profiles(mapping)
    keys = _parse_keys(mapping)
    _validate_profile_requirements(profiles, keys)
    return version, profiles, keys
