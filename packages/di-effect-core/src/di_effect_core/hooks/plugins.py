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

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
from di_effect_core.optional.core import require_callable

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
        'entry_point_group': {'type': 'string', 'minLength': 1},
        'extension_point': {'type': 'string', 'minLength': 1},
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
    """Plugin manifest helper."""

    name: str
    plugin_type: Optional[str] = None
    adapter_type: Optional[str] = None
    capabilities: Tuple[str, ...] = ()
    events: Tuple[str, ...] = ()
    entry_point_group: Optional[str] = None
    extension_point: Optional[str] = None
    schema_version: int = EVENT_SCHEMA_VERSION
    version: Optional[str] = None

    def to_dict(self) -> dict:
        """Serialize the manifest into a JSON-safe dictionary."""
        payload: Dict[str, Any] = {
            'name': self.name,
            'plugin_type': self.plugin_type,
            'adapter_type': self.adapter_type,
            'capabilities': list(self.capabilities),
            'events': list(self.events),
            'entry_point_group': self.entry_point_group,
            'extension_point': self.extension_point,
            'schema_version': self.schema_version,
            'version': self.version,
        }
        return typing_cast(Dict[str, Any], _safe_json(payload))

    def validate(self) -> List[dict]:
        """Validate the manifest and return issues."""
        return validate_manifest_payload(self.to_dict())


def manifest_schema() -> dict:
    """Return the plugin manifest JSON schema."""
    return MANIFEST_SCHEMA


def manifest_schema_json() -> str:
    """Return the plugin manifest schema as formatted JSON."""
    return json.dumps(MANIFEST_SCHEMA, indent=2, sort_keys=True)


def manifest_payload(manifest: object) -> Optional[dict]:
    """Coerce a manifest-like object into a JSON-safe payload."""
    if manifest is None:
        return None
    payload = _manifest_payload_from_object(manifest)
    if payload is None and isinstance(manifest, dict):
        payload = _manifest_mapping(manifest)
    if payload is None:
        details: Dict[str, Any] = {}
        for key in (
            'name',
            'plugin_type',
            'adapter_type',
            'capabilities',
            'events',
            'entry_point_group',
            'extension_point',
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


def validate_manifest_payload(manifest: Optional[object]) -> List[dict]:
    """Validate a manifest payload and return error details."""
    if manifest is None:
        return []
    if not isinstance(manifest, dict):
        return [_manifest_error('manifest', 'manifest must be a mapping', manifest)]
    manifest_payload = _manifest_mapping(manifest)
    errors: List[dict] = []
    _append_manifest_identity_errors(manifest_payload, errors)
    _append_manifest_schema_version_errors(manifest_payload, errors)
    _append_manifest_optional_string_errors(manifest_payload, errors)
    _append_manifest_sequence_errors(manifest_payload, errors)
    return errors


# ============================================================================
# Private Helpers
# ============================================================================


def _append_manifest_identity_errors(manifest: Dict[str, Any], errors: List[dict]) -> None:
    """Append required manifest identity field errors."""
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


def _manifest_mapping(value: object) -> Dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    return {str(key): item for key, item in value.items()}


def _append_manifest_schema_version_errors(
    manifest: Dict[str, Any],
    errors: List[dict],
) -> None:
    """Append schema-version validation errors."""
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
                    f'schema_version mismatch (expected {EVENT_SCHEMA_VERSION})',
                    schema_version,
                )
            )


def _append_manifest_optional_string_errors(
    manifest: Dict[str, Any],
    errors: List[dict],
) -> None:
    """Append optional string field validation errors."""
    if 'version' in manifest and not _is_non_empty_str(manifest.get('version')):
        errors.append(
            _manifest_error(
                'version',
                'version must be a non-empty string',
                manifest.get('version'),
            )
        )
    for field in ('entry_point_group', 'extension_point'):
        value = manifest.get(field)
        if field in manifest and value is not None and not _is_non_empty_str(value):
            errors.append(
                _manifest_error(
                    field,
                    f'{field} must be a non-empty string',
                    value,
                )
            )


def _append_manifest_sequence_errors(manifest: Dict[str, Any], errors: List[dict]) -> None:
    """Append sequence field validation errors."""
    for field in ('capabilities', 'events'):
        if field not in manifest:
            continue
        value = manifest.get(field)
        if value is None:
            continue
        try:
            items = tuple(value)
        except TypeError:
            errors.append(_manifest_error(field, f'{field} must be a sequence', value))
            continue
        for item in items:
            if not _is_non_empty_str(item):
                errors.append(
                    _manifest_error(
                        field,
                        f'{field} entries must be non-empty strings',
                        item,
                    )
                )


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
    """Build a manifest error payload."""
    payload: Dict[str, Any] = {
        'field': field,
        'message': message,
    }
    if value is not None:
        payload['value'] = _safe_json(value)
    return payload


def _is_non_empty_str(value: Optional[object]) -> bool:
    """Return whether value is a non-empty string."""
    return isinstance(value, str) and value.strip() != ''


def _safe_json(value: object) -> object:
    """Return a JSON-safe value."""
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(key): _safe_json(val) for key, val in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_safe_json(item) for item in value]
    return str(value)
