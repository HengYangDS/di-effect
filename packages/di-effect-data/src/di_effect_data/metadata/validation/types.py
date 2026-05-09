"""Metadata validation type rules.

Responsibility: Validate metadata values against registered metadata-key types.
Usage: Import from metadata validation workflows and focused tests.
Boundary: Value validation only; metadata traversal lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional

from typing_extensions import Final

from di_effect_data.metadata.registry.definitions.keys import RegistryKey

# ============================================================================
# Public API
# ============================================================================


def validate_value_type(key: str, value: object, registry_key: RegistryKey) -> Optional[str]:
    """Validate one metadata value against the registered key type."""
    validator = _TYPE_VALIDATORS.get(registry_key.type)
    if validator is None:
        return f"metadata '{key}' has unsupported type '{registry_key.type}'"
    return validator(key, value, registry_key)


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_str_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, str):
        return f"metadata '{key}' must be a string"
    return None


def _validate_bool_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, bool):
        return f"metadata '{key}' must be a boolean"
    return None


def _validate_int_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, int) or isinstance(value, bool):
        return f"metadata '{key}' must be an integer"
    return None


def _validate_float_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return f"metadata '{key}' must be a number"
    return None


def _validate_dict_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, Mapping):
        return f"metadata '{key}' must be a mapping"
    return None


def _validate_list_str_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, (list, tuple)):
        return f"metadata '{key}' must be a list of strings"
    if not all(isinstance(item, str) for item in value):
        return f"metadata '{key}' must be a list of strings"
    return None


def _validate_enum_type(key: str, value: object, registry_key: RegistryKey) -> Optional[str]:
    if not isinstance(value, str):
        return f"metadata '{key}' must be a string"
    if registry_key.enum and value not in registry_key.enum:
        return "metadata '{}' must be one of {}".format(key, ', '.join(registry_key.enum))
    return None


# ============================================================================
# Module State
# ============================================================================

_TYPE_VALIDATORS: Final[Dict[str, Callable[[str, object, RegistryKey], Optional[str]]]] = {
    'str': _validate_str_type,
    'bool': _validate_bool_type,
    'int': _validate_int_type,
    'float': _validate_float_type,
    'dict': _validate_dict_type,
    'list[str]': _validate_list_str_type,
    'enum': _validate_enum_type,
}
