"""Plugin manifest helpers and validation.

Responsibility: Define plugin manifest structures and checks so extensions stay centralized.
Usage: Use when validating plugin metadata.
Boundary: No plugin loading or execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast as typing_cast

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
from di_effect_core.optional.core import require_callable

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MANIFEST_SCHEMA_VERSION',
    'MANIFEST_SCHEMA',
    'Manifest',
    'manifest_schema',
    'manifest_schema_json',
    'manifest_payload',
    'validate_manifest_payload',
]

# ============================================================================
# Types and Constants
# ============================================================================

MANIFEST_SCHEMA_VERSION = 1
_MANIFEST_PAYLOAD_EXCEPTIONS = (AttributeError, RuntimeError, TypeError, ValueError)
MANIFEST_SCHEMA = {
    '$schema': 'https://json-schema.org/draft/2020-12/schema',
    '$id': 'https://di-effect.dev/schema/plugin-manifest.json',
    'title': 'di-effect plugin manifest',
    'type': 'object',
    'required': ['name'],
    'anyOf': [
        {'required': ['plugin_type']},
        {'required': ['adapter_type']},
    ],
    'properties': {
        'name': {'type': 'string', 'minLength': 1},
        'plugin_type': {'type': 'string', 'minLength': 1},
        'adapter_type': {'type': 'string', 'minLength': 1},
        'capabilities': {
            'type': 'array',
            'items': {'type': 'string', 'minLength': 1},
        },
        'events': {
            'type': 'array',
            'items': {'type': 'string', 'minLength': 1},
        },
        'schema_version': {
            'type': 'integer',
            'minimum': 1,
            'enum': [EVENT_SCHEMA_VERSION],
        },
        'version': {'type': 'string', 'minLength': 1},
    },
}

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class Manifest:
    """Plugin manifest helper.

    Attributes:
        name (str): Stored name.
        plugin_type (Optional[str]): Stored plugin type.
        adapter_type (Optional[str]): Stored adapter type.
        capabilities (Tuple[str, ...]): Stored capabilities.
        events (Tuple[str, ...]): Stored events.
        schema_version (int): Stored schema version.
        version (Optional[str]): Stored version.
    """

    name: str
    plugin_type: Optional[str] = None
    adapter_type: Optional[str] = None
    capabilities: Tuple[str, ...] = ()
    events: Tuple[str, ...] = ()
    schema_version: int = EVENT_SCHEMA_VERSION
    version: Optional[str] = None

    def to_dict(self) -> dict:
        """Serialize the manifest into a JSON-safe dictionary.

        Returns:
            dict: Dictionary representation of the manifest.
        """
        payload: Dict[str, Any] = {
            'name': self.name,
            'plugin_type': self.plugin_type,
            'adapter_type': self.adapter_type,
            'capabilities': list(self.capabilities),
            'events': list(self.events),
            'schema_version': self.schema_version,
            'version': self.version,
        }
        return typing_cast(Dict[str, Any], _safe_json(payload))

    def validate(self) -> List[dict]:
        """Validate the manifest and return issues.

        Returns:
            List[dict]: List of validation issue dictionaries (empty when valid).
        """
        return validate_manifest_payload(self.to_dict())


def manifest_schema() -> dict:
    """Return the plugin manifest JSON schema.

    Returns:
        dict: Computed result.
    """
    return MANIFEST_SCHEMA


def manifest_schema_json() -> str:
    """Return the plugin manifest schema as formatted JSON.

    Returns:
        str: JSON string representation of the schema.
    """
    return json.dumps(MANIFEST_SCHEMA, indent=2, sort_keys=True)


def manifest_payload(manifest: object) -> Optional[dict]:
    """Coerce a manifest-like object into a JSON-safe payload.

    Args:
        manifest (object): Manifest object or mapping to coerce.

    Returns:
        Optional[dict]: JSON-safe manifest payload or None if manifest is None.

    Notes:
        Falls back to object attributes when no mapping is provided.
    """
    if manifest is None:
        return None
    payload = _manifest_payload_from_object(manifest)
    if payload is None and isinstance(manifest, dict):
        payload = dict(manifest)
    if payload is None:
        details: Dict[str, Any] = {}
        for key in (
            'name',
            'plugin_type',
            'adapter_type',
            'capabilities',
            'events',
            'schema_version',
            'version',
        ):
            if hasattr(manifest, key):
                details[key] = getattr(manifest, key)
        if details:
            payload = details
    if payload is None:
        payload = {'value': str(manifest)}
    return typing_cast(Dict[str, Any], _safe_json(payload))


def validate_manifest_payload(manifest: Optional[object]) -> List[dict]:  # noqa: C901
    """Validate a manifest payload and return error details.

    Args:
        manifest (Optional[object]): Manifest payload to validate.

    Returns:
        List[dict]: List of error dictionaries (empty when valid).
    """
    if manifest is None:
        return []
    if not isinstance(manifest, dict):
        return [_manifest_error('manifest', 'manifest must be a mapping', manifest)]
    errors: List[dict] = []
    if not _is_non_empty_str(manifest.get('name')):
        errors.append(
            _manifest_error(
                'name',
                'name must be a non-empty string',
                manifest.get('name'),
            )
        )
    plugin_type = manifest.get('plugin_type')
    adapter_type = manifest.get('adapter_type')
    if not _is_non_empty_str(plugin_type) and not _is_non_empty_str(adapter_type):
        errors.append(
            _manifest_error(
                'plugin_type',
                'manifest must define plugin_type or adapter_type',
                plugin_type or adapter_type,
            )
        )
    if 'schema_version' in manifest:
        schema_version = manifest.get('schema_version')
        if not isinstance(schema_version, int) or schema_version < 1:
            errors.append(
                _manifest_error(
                    'schema_version',
                    'schema_version must be a positive integer',
                    schema_version,
                )
            )
        elif schema_version != EVENT_SCHEMA_VERSION:
            errors.append(
                _manifest_error(
                    'schema_version',
                    'schema_version mismatch (expected {0})'.format(EVENT_SCHEMA_VERSION),
                    schema_version,
                )
            )
    if 'version' in manifest and not _is_non_empty_str(manifest.get('version')):
        errors.append(
            _manifest_error(
                'version',
                'version must be a non-empty string',
                manifest.get('version'),
            )
        )
    for field in ('capabilities', 'events'):
        if field not in manifest:
            continue
        value = manifest.get(field)
        if value is None:
            continue
        try:
            items = tuple(value)
        except TypeError:
            errors.append(_manifest_error(field, '{0} must be a sequence'.format(field), value))
            continue
        for item in items:
            if not _is_non_empty_str(item):
                errors.append(
                    _manifest_error(
                        field,
                        '{0} entries must be non-empty strings'.format(field),
                        item,
                    )
                )
    return errors


# ============================================================================
# Private Helpers
# ============================================================================


def _manifest_payload_from_object(manifest: object) -> Optional[dict]:
    to_dict = getattr(manifest, 'to_dict', None)
    if to_dict is None:
        return None
    try:
        to_dict = require_callable(to_dict, message='manifest to_dict not callable')
    except AttributeError:
        return None
    try:
        payload = to_dict()
        if isinstance(payload, dict):
            return payload
        return None
    except _MANIFEST_PAYLOAD_EXCEPTIONS:
        return None


def _manifest_error(field: str, message: str, value: Optional[object] = None) -> dict:
    """Build a manifest error payload.

    Args:
        field (str): Input field.
        message (str): Input message.
        value (Optional[object]): Input value.

    Returns:
        dict: Computed result.
    """
    payload: Dict[str, Any] = {
        'field': field,
        'message': message,
    }
    if value is not None:
        payload['value'] = _safe_json(value)
    return payload


def _is_non_empty_str(value: Optional[object]) -> bool:
    """Return whether value is a non-empty string.

    Args:
        value (Optional[object]): Input value.

    Returns:
        bool: Computed result.
    """
    return isinstance(value, str) and value.strip() != ''


def _safe_json(value: object) -> object:
    """Return a JSON-safe value.

    Args:
        value (object): Input value.

    Returns:
        object: Computed result.
    """
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(key): _safe_json(val) for key, val in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_safe_json(item) for item in value]
    return str(value)
