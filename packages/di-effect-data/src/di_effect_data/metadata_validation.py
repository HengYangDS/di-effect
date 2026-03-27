"""Metadata validation helpers.

Responsibility: Validate metadata keys, types, and policy semantics.
Usage: Use to lint metadata before pipeline execution.
Boundary: Does not persist metadata or enforce runtime policy.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import cast

from typing_extensions import Final

from di_effect_core.diagnostics.validation import issue
from di_effect_core.policy.engine import PolicyEngine
from di_effect_data.metadata_policy.core import validate_policy_semantics
from di_effect_data.metadata_registry.constants import _ALLOWED_SCOPES
from di_effect_data.metadata_registry.constants import LEVEL_ERROR
from di_effect_data.metadata_registry.constants import LEVEL_WARNING
from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata_registry.models import RegistryKey
from di_effect_data.metadata_registry.parsing import is_valid_metadata_key
from di_effect_data.metadata_registry.registry import MetadataRegistry

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'validate_metadata',
]

# ============================================================================
# Public API
# ============================================================================


def validate_metadata(  # noqa: C901 - explicit validation path
    metadata: Optional[Mapping[object, object]],
    *,
    registry: Optional[MetadataRegistry] = None,
    strict: bool = False,
    scope: Optional[str] = None,
    profile: Optional[str] = None,
    policy_engine: Optional[PolicyEngine] = None,
) -> list:
    """Validate metadata keys, types, and policy semantics.

    Args:
        metadata (Optional[Mapping[object, object]]): Metadata mapping.
        registry (Optional[MetadataRegistry]): Input registry.
        strict (bool): Input strict.
        scope (Optional[str]): Input scope.
        profile (Optional[str]): Input profile.
        policy_engine (Optional[PolicyEngine]): Input policy engine.

    Returns:
        list: Computed result.
    """
    issues = []
    if not metadata:
        return issues

    registry = registry or DEFAULT_METADATA_REGISTRY

    if scope is not None and scope not in _ALLOWED_SCOPES:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message="metadata scope '{0}' is invalid".format(scope),
            )
        )
        return issues

    for key, value in metadata.items():
        if not isinstance(key, str):
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='metadata key must be a string',
                    key=str(key),
                )
            )
            continue
        if not is_valid_metadata_key(key):
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message='metadata key must be lower-case and dot-separated',
                    key=key,
                )
            )
            continue

        if registry.allow_all:
            continue

        registry_key = registry.get_key(key)
        if registry_key is None:
            level = LEVEL_ERROR if strict else LEVEL_WARNING
            issues.append(
                issue(
                    level=level,
                    message='metadata key not registered',
                    key=key,
                )
            )
            continue

        if scope is not None and registry_key.scope != scope:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message="metadata key not allowed for '{0}' scope".format(scope),
                    key=key,
                )
            )

        type_error = _validate_value_type(key, value, registry_key)
        if type_error:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message=type_error,
                    key=key,
                )
            )

    metadata_str = cast(Mapping[str, object], metadata)

    if profile:
        issues.extend(_validate_required_keys(metadata_str, registry, profile, strict, scope))

    issues.extend(
        validate_policy_semantics(
            metadata_str,
            scope=scope,
            strict=strict,
            policy_engine=policy_engine,
        )
    )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_required_keys(
    metadata: Mapping[str, object],
    registry: MetadataRegistry,
    profile: str,
    strict: bool,
    scope: Optional[str],
) -> list:
    """Validate required keys.

    Args:
        metadata (Mapping[str, object]): Metadata mapping.
        registry (MetadataRegistry): Input registry.
        profile (str): Input profile.
        strict (bool): Input strict.
        scope (Optional[str]): Input scope.

    Returns:
        list: Computed result.
    """
    issues = []
    selected = registry.get_profile(profile)
    if selected is None:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message="validation profile '{0}' is not registered".format(profile),
            )
        )
        return issues

    for key in selected.required:
        reg_key = registry.get_key(key)
        if reg_key is None:
            continue
        if scope is not None and reg_key.scope != scope:
            continue
        if key not in metadata:
            level = LEVEL_ERROR if strict else LEVEL_WARNING
            issues.append(
                issue(
                    level=level,
                    message="missing required metadata key '{0}'".format(key),
                    key=key,
                )
            )
    return issues


def _validate_value_type(key: str, value: object, registry_key: RegistryKey) -> Optional[str]:
    """Validate value type.

    Args:
        key (str): Lookup key.
        value (object): Input value.
        registry_key (RegistryKey): Input registry key.

    Returns:
        Optional[str]: Computed result.
    """
    validator = _TYPE_VALIDATORS.get(registry_key.type)
    if validator is None:
        return "metadata '{0}' has unsupported type '{1}'".format(key, registry_key.type)
    return validator(key, value, registry_key)


def _validate_str_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    """Validate str type.

    Args:
        key (str): Lookup key.
        value (object): Input value.
        _registry_key (RegistryKey): Input  registry key.

    Returns:
        Optional[str]: Computed result.
    """
    if not isinstance(value, str):
        return "metadata '{0}' must be a string".format(key)
    return None


def _validate_bool_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    """Validate bool type.

    Args:
        key (str): Lookup key.
        value (object): Input value.
        _registry_key (RegistryKey): Input  registry key.

    Returns:
        Optional[str]: Computed result.
    """
    if not isinstance(value, bool):
        return "metadata '{0}' must be a boolean".format(key)
    return None


def _validate_int_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    """Validate int type.

    Args:
        key (str): Lookup key.
        value (object): Input value.
        _registry_key (RegistryKey): Input  registry key.

    Returns:
        Optional[str]: Computed result.
    """
    if not isinstance(value, int) or isinstance(value, bool):
        return "metadata '{0}' must be an integer".format(key)
    return None


def _validate_float_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    """Validate float type.

    Args:
        key (str): Lookup key.
        value (object): Input value.
        _registry_key (RegistryKey): Input  registry key.

    Returns:
        Optional[str]: Computed result.
    """
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return "metadata '{0}' must be a number".format(key)
    return None


def _validate_dict_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    """Validate dict type.

    Args:
        key (str): Lookup key.
        value (object): Input value.
        _registry_key (RegistryKey): Input  registry key.

    Returns:
        Optional[str]: Computed result.
    """
    if not isinstance(value, Mapping):
        return "metadata '{0}' must be a mapping".format(key)
    return None


def _validate_list_str_type(key: str, value: object, _registry_key: RegistryKey) -> Optional[str]:
    """Validate list str type.

    Args:
        key (str): Lookup key.
        value (object): Input value.
        _registry_key (RegistryKey): Input  registry key.

    Returns:
        Optional[str]: Computed result.
    """
    if not isinstance(value, (list, tuple)):
        return "metadata '{0}' must be a list of strings".format(key)
    if not all(isinstance(item, str) for item in value):
        return "metadata '{0}' must be a list of strings".format(key)
    return None


def _validate_enum_type(key: str, value: object, registry_key: RegistryKey) -> Optional[str]:
    """Validate enum type.

    Args:
        key (str): Lookup key.
        value (object): Input value.
        registry_key (RegistryKey): Input registry key.

    Returns:
        Optional[str]: Computed result.
    """
    if not isinstance(value, str):
        return "metadata '{0}' must be a string".format(key)
    if registry_key.enum and value not in registry_key.enum:
        return "metadata '{0}' must be one of {1}".format(key, ', '.join(registry_key.enum))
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
