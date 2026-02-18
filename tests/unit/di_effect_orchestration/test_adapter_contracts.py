"""Contract tests for orchestration adapter manifests and exports."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_orchestration.adapters import CAP_EXPORT
from di_effect_orchestration.adapters import CAP_EXPORT_FORMAT_DAG
from di_effect_orchestration.adapters import CAP_EXPORT_FORMAT_DEFINITION
from di_effect_orchestration.adapters import CAP_EXPORT_FORMAT_PAYLOAD
from di_effect_orchestration.adapters import CAP_VALIDATE
from di_effect_orchestration.adapters import AdapterManifest
from di_effect_orchestration.airflow import AirflowAdapter
from di_effect_orchestration.contracts import assert_export_deterministic
from di_effect_orchestration.contracts import assert_export_format_errors
from di_effect_orchestration.contracts import assert_manifest
from di_effect_orchestration.dagster import DagsterAdapter
from di_effect_orchestration.dolphinscheduler import DolphinSchedulerAdapter
from di_effect_orchestration.prefect import PrefectAdapter

# ============================================================================
# Tests
# ============================================================================


def test_adapter_contracts(pipeline_spec_factory):
    spec = pipeline_spec_factory()
    adapters = (
        AirflowAdapter(),
        DagsterAdapter(),
        PrefectAdapter(),
        DolphinSchedulerAdapter(),
    )
    for adapter in adapters:
        assert_manifest(adapter)
        assert_export_deterministic(adapter, spec)
        assert_export_format_errors(adapter, spec)


def test_adapter_manifest_export_formats():
    assert_manifest(AirflowAdapter(), require_formats=('dict', 'dag'))
    assert_manifest(DagsterAdapter(), require_formats=('dict',))
    assert_manifest(PrefectAdapter(), require_formats=('dict',))
    assert_manifest(DolphinSchedulerAdapter(), require_formats=('dict', 'payload', 'definition'))


def test_adapter_manifest_capabilities():
    manifest = AirflowAdapter().manifest()
    assert CAP_EXPORT_FORMAT_DAG in manifest.capabilities

    manifest = DolphinSchedulerAdapter().manifest()
    assert CAP_EXPORT_FORMAT_PAYLOAD in manifest.capabilities
    assert CAP_EXPORT_FORMAT_DEFINITION in manifest.capabilities


def test_assert_manifest_rejects_invalid_manifest():
    class DummyAdapter:
        def manifest(self):
            return {'name': 'bad'}

    with pytest.raises(TypeError):
        assert_manifest(DummyAdapter())


def test_assert_manifest_missing_capabilities():
    class DummyAdapter:
        def manifest(self):
            return AdapterManifest(
                name='demo',
                adapter_type='orchestration',
                export_formats=('dict',),
                capabilities=(CAP_EXPORT,),
            )

    with pytest.raises(AssertionError, match='missing capabilities'):
        assert_manifest(DummyAdapter())


def test_assert_manifest_missing_formats():
    class DummyAdapter:
        def manifest(self):
            return AdapterManifest(
                name='demo',
                adapter_type='orchestration',
                export_formats=(),
                capabilities=(CAP_EXPORT, CAP_VALIDATE),
            )

    with pytest.raises(AssertionError, match='missing export formats'):
        assert_manifest(DummyAdapter(), require_formats=('dict',))


def test_assert_export_payload_missing_keys():
    with pytest.raises(AssertionError, match='export payload missing keys'):
        from di_effect_orchestration.contracts import assert_export_payload

        assert_export_payload({})


def test_assert_export_deterministic_requires_stable_payload(pipeline_spec_factory):
    spec = pipeline_spec_factory()

    class DummyAdapter:
        def manifest(self):
            return AdapterManifest(
                name='demo',
                adapter_type='orchestration',
                export_formats=('dict',),
                capabilities=(CAP_EXPORT, CAP_VALIDATE),
            )

        def export(self, _spec, _context=None, **_kwargs):
            return {'value': object()}

    with pytest.raises(AssertionError, match='deterministic'):
        assert_export_deterministic(DummyAdapter(), spec)


def test_assert_export_format_errors_requires_value_error(pipeline_spec_factory):
    spec = pipeline_spec_factory()

    class DummyAdapter:
        def manifest(self):
            return AdapterManifest(
                name='demo',
                adapter_type='orchestration',
                export_formats=('dict',),
                capabilities=(CAP_EXPORT, CAP_VALIDATE),
            )

        def export(self, _spec, _context=None, **_kwargs):
            return {'nodes': [], 'edges': [], 'pipeline_metadata': {}, 'tasks': {}, 'context': {}}

    with pytest.raises(AssertionError, match='reject unknown'):
        assert_export_format_errors(DummyAdapter(), spec)


def test_assert_export_format_errors_handles_existing_bad_format(pipeline_spec_factory):
    spec = pipeline_spec_factory()

    class DummyAdapter:
        def manifest(self):
            return AdapterManifest(
                name='demo',
                adapter_type='orchestration',
                export_formats=('dict', 'invalid.format'),
                capabilities=(CAP_EXPORT, CAP_VALIDATE),
            )

        def export(self, _spec, _context=None, **kwargs):
            if kwargs.get('export_format', '').startswith('invalid.format'):
                raise ValueError('bad format')
            return {'nodes': [], 'edges': [], 'pipeline_metadata': {}, 'tasks': {}, 'context': {}}

    assert_export_format_errors(DummyAdapter(), spec)
