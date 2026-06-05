"""Tests for quant daily orchestration helper surfaces."""

# ============================================================================
# Imports
# ============================================================================

import sys

import pytest

import examples.data_platform.quant._daily_factor_pipeline._orchestration as _orchestration
import examples.data_platform.quant._daily_factor_pipeline._projections as _projections
from tests._namespace import TestNamespace
from tests._namespace import module_double

# ============================================================================
# Tests
# ============================================================================


def test_build_quant_daily_compiled_source_routes_base_variant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}
    fake_spec = object()
    fake_pipeline_module = module_double(
        'examples.data_platform.quant._daily_factor_pipeline._pipeline.pipelines'
    )

    def _fake_build_quant_daily_pipeline(**kwargs: object) -> object:
        calls['build_kwargs'] = dict(kwargs)
        return fake_spec

    def _fake_compile_orchestration_source(spec: object, _context: object = None) -> str:
        calls['compiled_spec'] = spec
        return 'compiled-base'

    fake_pipeline_module._build_quant_daily_pipeline = _fake_build_quant_daily_pipeline
    monkeypatch.setitem(
        sys.modules,
        'examples.data_platform.quant._daily_factor_pipeline._pipeline.pipelines',
        fake_pipeline_module,
    )
    monkeypatch.setattr(
        _orchestration,
        'compile_orchestration_source',
        _fake_compile_orchestration_source,
    )

    compiled = _orchestration.build_quant_daily_compiled_source(
        variant=_orchestration.QUANT_DAILY_VARIANT_BASE,
        trade_date='2026-01-02',
    )

    assert compiled == 'compiled-base'
    assert calls['compiled_spec'] is fake_spec
    assert calls['build_kwargs']['trade_date'] == '2026-01-02'


def test_build_quant_daily_compiled_source_routes_airflow_variant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}
    fake_spec = object()
    fake_airflow_module = module_double(
        'examples.data_platform.quant._daily_factor_pipeline._airflow.pipeline'
    )

    def _fake_build_quant_daily_airflow_pipeline(**kwargs: object) -> object:
        calls['build_kwargs'] = dict(kwargs)
        return fake_spec

    fake_airflow_module._build_quant_daily_airflow_pipeline = (
        _fake_build_quant_daily_airflow_pipeline
    )
    monkeypatch.setitem(
        sys.modules,
        'examples.data_platform.quant._daily_factor_pipeline._airflow.pipeline',
        fake_airflow_module,
    )
    monkeypatch.setattr(
        _orchestration,
        'compile_orchestration_source',
        lambda spec, _context=None: ('compiled-airflow', spec),
    )

    compiled = _orchestration.build_quant_daily_compiled_source(
        variant=_orchestration.QUANT_DAILY_VARIANT_AIRFLOW,
        trade_date='2026-01-03',
    )

    assert compiled == ('compiled-airflow', fake_spec)
    assert calls['build_kwargs']['trade_date'] == '2026-01-03'


def test_build_quant_daily_compiled_source_rejects_unknown_variant() -> None:
    with pytest.raises(ValueError, match='variant must be one of'):
        _orchestration.build_quant_daily_compiled_source(variant='unknown')


def test_build_quant_daily_airflow_projection_bundle_routes_airflow_variant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}
    fake_compiled = object()
    step_runner = object()

    monkeypatch.setattr(
        _projections,
        '_run_quant_daily_airflow_step',
        step_runner,
    )

    def _fake_build_quant_daily_compiled_source(**kwargs: object) -> object:
        calls['build_kwargs'] = dict(kwargs)
        return fake_compiled

    monkeypatch.setattr(
        _projections,
        'build_quant_daily_compiled_source',
        _fake_build_quant_daily_compiled_source,
    )

    def _fake_build_airflow_projection_bundle(
        source: object, *, task_factory: object, include_dag: object = True
    ) -> str:
        calls['source'] = source
        calls['include_dag'] = include_dag
        calls['task_payload'] = task_factory(fake_compiled, TestNamespace(name='extract'))
        return 'airflow-bundle'

    monkeypatch.setattr(
        _projections,
        'build_airflow_projection_bundle',
        _fake_build_airflow_projection_bundle,
    )

    assert _projections.build_quant_daily_airflow_projection_bundle() == 'airflow-bundle'
    assert calls['source'] is fake_compiled
    assert calls['build_kwargs']['variant'] == _orchestration.QUANT_DAILY_VARIANT_AIRFLOW
    assert calls['include_dag'] is True
    assert calls['task_payload'] == {
        'python_callable': step_runner,
        'op_kwargs': {'step_name': 'extract'},
    }


def test_build_quant_daily_prefect_projection_bundle_routes_compiled_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}
    fake_compiled = object()

    def _fake_build_quant_daily_compiled_source(**kwargs: object) -> object:
        calls['build_kwargs'] = dict(kwargs)
        return fake_compiled

    def _fake_build_prefect_projection_bundle(source: object, *, include_flow: object) -> str:
        calls['projection_call'] = {'source': source, 'include_flow': include_flow}
        return 'prefect-bundle'

    monkeypatch.setattr(
        _projections,
        'build_quant_daily_compiled_source',
        _fake_build_quant_daily_compiled_source,
    )
    monkeypatch.setattr(
        _projections,
        'build_prefect_projection_bundle',
        _fake_build_prefect_projection_bundle,
    )

    assert (
        _projections.build_quant_daily_prefect_projection_bundle(include_flow=False)
        == 'prefect-bundle'
    )
    assert calls['projection_call'] == {'source': fake_compiled, 'include_flow': False}


def test_build_quant_daily_dolphinscheduler_projection_bundle_routes_runtime_targets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}
    fake_compiled = object()

    def _fake_build_quant_daily_compiled_source(**kwargs: object) -> object:
        calls['build_kwargs'] = dict(kwargs)
        return fake_compiled

    monkeypatch.setattr(
        _projections,
        'build_quant_daily_compiled_source',
        _fake_build_quant_daily_compiled_source,
    )

    def _fake_build_dolphinscheduler_projection_bundle(
        source: object,
        *,
        base_url: object = None,
        project_code: object = None,
        token: object = None,
    ) -> str:
        calls['projection_call'] = {
            'source': source,
            'base_url': base_url,
            'project_code': project_code,
            'token': token,
        }
        return 'dolphinscheduler-bundle'

    monkeypatch.setattr(
        _projections,
        'build_dolphinscheduler_projection_bundle',
        _fake_build_dolphinscheduler_projection_bundle,
    )

    assert (
        _projections.build_quant_daily_dolphinscheduler_projection_bundle(
            trade_date='2026-01-03',
            base_url='http://localhost:12345',
            project_code='demo',
            token='token',
        )
        == 'dolphinscheduler-bundle'
    )
    assert calls['build_kwargs']['trade_date'] == '2026-01-03'
    assert calls['projection_call'] == {
        'source': fake_compiled,
        'base_url': 'http://localhost:12345',
        'project_code': 'demo',
        'token': 'token',
    }
