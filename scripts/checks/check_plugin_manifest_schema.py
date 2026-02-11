"""Check plugin manifest schema consistency."""

import json
import os
import sys
from pathlib import Path
from typing import List

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._script_utils import build_pythonpath  # noqa: E402

for entry in build_pythonpath(SCRIPT_ROOT).split(os.pathsep):
    if entry and entry not in sys.path:
        sys.path.insert(0, entry)

from di_effect_core.events import EVENT_SCHEMA_VERSION  # noqa: E402
from di_effect_core.plugins import Manifest  # noqa: E402
from di_effect_core.plugins import manifest_schema  # noqa: E402
from di_effect_core.plugins import manifest_schema_json  # noqa: E402
from di_effect_core.plugins import validate_manifest_payload  # noqa: E402


def _append_error(errors: List[str], message: str) -> None:
    errors.append(message)


def _check_schema(errors: List[str]) -> None:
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


if __name__ == '__main__':
    raise SystemExit(main())
