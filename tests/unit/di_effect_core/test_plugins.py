"""Tests for plugin manifest helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
from di_effect_core.hooks.plugins import Manifest
from di_effect_core.hooks.plugins import manifest_payload
from di_effect_core.hooks.plugins import manifest_schema
from di_effect_core.hooks.plugins import manifest_schema_json
from di_effect_core.hooks.plugins import validate_manifest_payload
from tests._json import parse_json_mapping_text

# ============================================================================
# Tests
# ============================================================================


def test_manifest_to_dict_and_validate() -> None:
    manifest = Manifest(
        name='demo',
        plugin_type='cli',
        capabilities=('doctor.plan',),
        events=('di.*',),
        entry_point_group='di_effect_cli.plugins',
        extension_point='demo',
        version='0.1.0',
    )
    payload = manifest.to_dict()
    assert payload['name'] == 'demo'
    assert payload['entry_point_group'] == 'di_effect_cli.plugins'
    assert payload['extension_point'] == 'demo'
    assert payload['schema_version'] == EVENT_SCHEMA_VERSION
    assert validate_manifest_payload(payload) == []
    assert manifest.validate() == []


def test_manifest_validation_errors() -> None:
    errors = validate_manifest_payload({'name': '', 'plugin_type': '', 'schema_version': 'bad'})
    assert errors


def test_manifest_validation_rejects_empty_extension_fields() -> None:
    errors = validate_manifest_payload(
        {
            'name': 'demo',
            'plugin_type': 'cli',
            'entry_point_group': '',
            'extension_point': 123,
        }
    )
    messages = {err['message'] for err in errors}
    assert any('entry_point_group must be a non-empty string' in msg for msg in messages)
    assert any('extension_point must be a non-empty string' in msg for msg in messages)


def test_manifest_schema_json_roundtrip() -> None:
    schema_json = manifest_schema_json()
    payload = parse_json_mapping_text(schema_json)
    assert payload['title'] == manifest_schema().get('title')


def test_manifest_payload_handles_none() -> None:
    assert manifest_payload(None) is None


def test_manifest_payload_from_dict() -> None:
    payload = manifest_payload({'name': 'demo'})
    assert payload['name'] == 'demo'


def test_manifest_payload_from_object_attributes() -> None:
    class _Plugin:
        name = 'demo'
        plugin_type = 'cli'
        capabilities = ('cap',)
        events = ('evt',)
        entry_point_group = 'di_effect_cli.plugins'
        extension_point = 'demo'
        schema_version = EVENT_SCHEMA_VERSION
        version = '1.0.0'

    payload = manifest_payload(_Plugin())
    assert payload['name'] == 'demo'
    assert payload['plugin_type'] == 'cli'
    assert payload['entry_point_group'] == 'di_effect_cli.plugins'


def test_manifest_payload_from_to_dict_error_fallback() -> None:
    class _Plugin:
        name = 'demo'
        plugin_type = 'cli'
        schema_version = EVENT_SCHEMA_VERSION

        def to_dict(self) -> NoReturn:
            raise ValueError('boom')

    payload = manifest_payload(_Plugin())
    assert payload['name'] == 'demo'
    assert payload['plugin_type'] == 'cli'


def test_manifest_payload_falls_back_to_value() -> None:
    class _Plugin:
        def __str__(self) -> str:
            return 'weird'

    payload = manifest_payload(_Plugin())
    assert payload['value'] == 'weird'


def test_validate_manifest_payload_additional_errors() -> None:
    errors = validate_manifest_payload('not-a-dict')
    assert errors
    errors = validate_manifest_payload(
        {
            'name': 'demo',
            'plugin_type': 'cli',
            'schema_version': EVENT_SCHEMA_VERSION + 1,
            'version': 123,
            'capabilities': 123,
        }
    )
    messages = {err['message'] for err in errors}
    assert any('schema_version mismatch' in msg for msg in messages)
    assert any('version must be a non-empty string' in msg for msg in messages)
    assert any('capabilities must be a sequence' in msg for msg in messages)


def test_validate_manifest_payload_none_returns_empty() -> None:
    assert validate_manifest_payload(None) == []


def test_validate_manifest_payload_schema_version_invalid() -> None:
    errors = validate_manifest_payload(
        {
            'name': 'demo',
            'plugin_type': 'cli',
            'schema_version': 0,
        }
    )
    assert errors


def test_validate_manifest_payload_optional_sequence_fields() -> None:
    errors = validate_manifest_payload(
        {
            'name': 'demo',
            'plugin_type': 'cli',
            'schema_version': EVENT_SCHEMA_VERSION,
            'capabilities': None,
            'events': [''],
        }
    )
    messages = {err['message'] for err in errors}
    assert any('events entries must be non-empty strings' in msg for msg in messages)


def test_validate_manifest_payload_without_schema_version() -> None:
    errors = validate_manifest_payload({'name': 'demo', 'plugin_type': 'cli'})
    assert errors == []


def test_manifest_payload_handles_non_json_values() -> None:
    class _Weird:
        def __str__(self) -> str:
            return 'weird'

    class _Plugin:
        name = 'demo'
        plugin_type = 'cli'
        capabilities = (_Weird(),)
        events = ()
        schema_version = EVENT_SCHEMA_VERSION

    payload = manifest_payload(_Plugin())
    assert payload['capabilities'] == ['weird']
