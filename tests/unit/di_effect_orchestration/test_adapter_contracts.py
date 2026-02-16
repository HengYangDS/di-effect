"""Contract tests for orchestration adapter manifests and exports."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_orchestration.adapters import CAP_EXPORT_FORMAT_DAG
from di_effect_orchestration.adapters import CAP_EXPORT_FORMAT_DEFINITION
from di_effect_orchestration.adapters import CAP_EXPORT_FORMAT_PAYLOAD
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
