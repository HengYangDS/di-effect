"""Tests for orchestration projection bundles over precompiled sources."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_orchestration.platforms.airflow import AirflowAdapter
from di_effect_orchestration.platforms.dagster import DagsterAdapter
from di_effect_orchestration.platforms.dolphinscheduler import DolphinSchedulerAdapter
from di_effect_orchestration.platforms.prefect import PrefectAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.projection_bundle import build_projection_bundle

# ============================================================================
# Tests
# ============================================================================


def test_build_projection_bundle_projects_one_precompiled_source_to_many_adapters(
    pipeline_spec_factory: object,
) -> None:
    spec = pipeline_spec_factory()
    compiled = compile_orchestration_source(spec, None)

    adapters = {
        'airflow': AirflowAdapter(),
        'dagster': DagsterAdapter(),
        'prefect': PrefectAdapter(),
        'dolphinscheduler': DolphinSchedulerAdapter(),
    }

    bundle = build_projection_bundle(
        compiled,
        adapters=adapters,
    )

    assert bundle.source is compiled
    assert bundle.projection('airflow') == AirflowAdapter().export(compiled)
    assert bundle.projection('dagster') == DagsterAdapter().export(compiled)
    assert bundle.projection('prefect') == PrefectAdapter().export(compiled)
    assert bundle.projection('dolphinscheduler') == DolphinSchedulerAdapter().export(compiled)


def test_projection_bundle_reports_projection_membership(pipeline_spec_factory: object) -> None:
    spec = pipeline_spec_factory()
    compiled = compile_orchestration_source(spec, None)

    bundle = build_projection_bundle(
        compiled,
        adapters={'airflow': AirflowAdapter()},
    )

    assert bundle.has_projection('airflow') is True
    assert bundle.has_projection('prefect') is False


def test_build_projection_bundle_supports_per_adapter_export_formats(
    pipeline_spec_factory: object,
) -> None:
    spec = pipeline_spec_factory()
    compiled = compile_orchestration_source(spec, None)

    bundle = build_projection_bundle(
        compiled,
        adapters={
            'prefect': PrefectAdapter(),
            'dolphinscheduler': DolphinSchedulerAdapter(),
        },
        export_formats={
            'prefect': 'deployment',
            'dolphinscheduler': 'definition',
        },
    )

    assert bundle.projection('prefect')['flow_name'] == spec.name
    assert bundle.projection('dolphinscheduler')['name'] == spec.name


def test_build_projection_bundle_rejects_raw_spec_input(pipeline_spec_factory: object) -> None:
    spec = pipeline_spec_factory()
    with pytest.raises(TypeError, match='requires a CompiledOrchestrationSource'):
        build_projection_bundle(
            spec,
            adapters={'airflow': AirflowAdapter()},
        )
