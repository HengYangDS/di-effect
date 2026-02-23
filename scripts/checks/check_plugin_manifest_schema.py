"""Check plugin manifest schema consistency."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import List

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._logging import emit_line
from scripts._shared._script_utils import apply_sys_path

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _append_error(errors: List[str], message: str) -> None:
    """Return append error."""
    errors.append(message)


def _check_schema(errors: List[str]) -> None:
    """Build check schema."""
    from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
    from di_effect_core.hooks.plugins import manifest_schema
    from di_effect_core.hooks.plugins import manifest_schema_json

    schema = manifest_schema()
    if not isinstance(schema, dict):
        _append_error(errors, 'Schema must be a dict.')
        return
    required = set(schema.get('required', []))
    if 'name' not in required:
        _append_error(errors, 'Schema must require "name".')
    any_of = schema.get('anyOf', [])
    if not any_of:
        _append_error(errors, 'Schema must define anyOf for plugin_type/adapter_type.')
    properties = schema.get('properties', {})
    if not isinstance(properties, dict):
        _append_error(errors, 'Schema properties must be a dict.')
        return
    schema_version = properties.get('schema_version', {})
    enum_values = schema_version.get('enum') if isinstance(schema_version, dict) else None
    if enum_values is None or EVENT_SCHEMA_VERSION not in enum_values:
        _append_error(errors, 'Schema schema_version must include current EVENT_SCHEMA_VERSION.')
    try:
        json.loads(manifest_schema_json())
    except json.JSONDecodeError:
        _append_error(errors, 'Schema JSON must be valid.')


def _check_validation(errors: List[str]) -> None:
    """Return check validation."""
    from di_effect_core.hooks.plugins import Manifest
    from di_effect_core.hooks.plugins import validate_manifest_payload

    sample = Manifest(
        name='demo',
        plugin_type='cli',
        capabilities=('doctor.plan',),
        events=('di.*',),
        version='0.1.0',
    )
    if validate_manifest_payload(sample.to_dict()):
        _append_error(errors, 'Valid manifest payload should not produce errors.')
    invalid_errors = validate_manifest_payload(
        {'name': '', 'plugin_type': '', 'schema_version': 'bad', 'events': ['']}
    )
    if not invalid_errors:
        _append_error(errors, 'Invalid manifest payload should produce errors.')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    apply_sys_path(SCRIPT_ROOT)
    errors: List[str] = []
    _check_schema(errors)
    _check_validation(errors)
    if errors:
        emit_line('Plugin manifest schema check failed:')
        for message in errors:
            emit_line('- {0}'.format(message))
        return 1
    emit_line('Plugin manifest schema check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
