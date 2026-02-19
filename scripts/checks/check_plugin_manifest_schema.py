"""Check plugin manifest schema consistency."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from typing import List

from scripts._shared._bootstrap import configure_pycache_prefix

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]


def _bootstrap() -> None:
    """Internal helper for bootstrap."""
    if str(SCRIPT_ROOT) not in sys.path:
        sys.path.insert(0, str(SCRIPT_ROOT))
    configure_pycache_prefix(SCRIPT_ROOT)

    packages_dir = SCRIPT_ROOT / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))


# ============================================================================
# Helpers
# ============================================================================


def _append_error(errors: List[str], message: str) -> None:
    """Internal helper for append error."""
    errors.append(message)


def _check_schema(errors: List[str]) -> None:
    """Internal helper for check schema."""
    from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
    from di_effect_core.plugins import manifest_schema
    from di_effect_core.plugins import manifest_schema_json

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
    """Internal helper for check validation."""
    from di_effect_core.plugins import Manifest
    from di_effect_core.plugins import validate_manifest_payload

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


def main() -> int:
    _bootstrap()
    errors: List[str] = []
    _check_schema(errors)
    _check_validation(errors)
    if errors:
        print('Plugin manifest schema check failed:')
        for message in errors:
            print('- {0}'.format(message))
        return 1
    print('Plugin manifest schema check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
