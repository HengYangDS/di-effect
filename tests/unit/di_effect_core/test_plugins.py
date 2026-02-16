"""Tests for plugin manifest helpers."""

# ============================================================================
# Imports
# ============================================================================

import json

from di_effect_core.events import EVENT_SCHEMA_VERSION
from di_effect_core.plugins import Manifest
from di_effect_core.plugins import manifest_schema
from di_effect_core.plugins import manifest_schema_json
from di_effect_core.plugins import validate_manifest_payload

# ============================================================================
# Tests
# ============================================================================


def test_manifest_to_dict_and_validate():
    manifest = Manifest(
        name='demo',
        plugin_type='cli',
        capabilities=('doctor.plan',),
        events=('di.*',),
        version='0.1.0',
    )
    payload = manifest.to_dict()
    assert payload['name'] == 'demo'
    assert payload['schema_version'] == EVENT_SCHEMA_VERSION
    assert validate_manifest_payload(payload) == []


def test_manifest_validation_errors():
    errors = validate_manifest_payload({'name': '', 'plugin_type': '', 'schema_version': 'bad'})
    assert errors


def test_manifest_schema_json_roundtrip():
    schema_json = manifest_schema_json()
    payload = json.loads(schema_json)
    assert payload['title'] == manifest_schema().get('title')
