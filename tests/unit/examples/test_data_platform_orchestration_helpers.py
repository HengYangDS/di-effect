"""Tests for data-platform hot-path orchestration helper surfaces."""

# ============================================================================
# Imports
# ============================================================================

import sys

import pytest

import examples.solutions.data_platform._orchestration as _orchestration
import examples.solutions.data_platform._projections as _projections
from tests._namespace import TestNamespace
from tests._namespace import module_double

# ============================================================================
# Tests
# ============================================================================


def test_build_hot_path_l1_skeleton_compiled_source_routes_through_compile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}
    fake_spec = object()
    fake_hot_path_module = module_double('examples.solutions.data_platform.hot_path')

    def _fake_build_hot_path_l1_skeleton_spec(**kwargs: object) -> object:
        calls['build_kwargs'] = dict(kwargs)
        return fake_spec

    fake_hot_path_module.build_hot_path_l1_skeleton_spec = _fake_build_hot_path_l1_skeleton_spec
    monkeypatch.setitem(
        sys.modules,
        'examples.solutions.data_platform.hot_path',
        fake_hot_path_module,
    )
    monkeypatch.setattr(
        _orchestration,
        'compile_orchestration_source',
        lambda spec, _context=None: ('compiled-l1', spec),
    )

    compiled = _orchestration.build_hot_path_l1_skeleton_compiled_source()

    assert compiled == ('compiled-l1', fake_spec)
    assert calls['build_kwargs']['data_map_path'] is None


def test_build_hot_path_reconcile_compiled_source_routes_through_compile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_spec = object()
    fake_hot_path_module = module_double('examples.solutions.data_platform.hot_path')

    fake_hot_path_module.build_hot_path_reconcile_spec = lambda **_kwargs: fake_spec
    monkeypatch.setitem(
        sys.modules,
        'examples.solutions.data_platform.hot_path',
        fake_hot_path_module,
    )
    monkeypatch.setattr(
        _orchestration,
        'compile_orchestration_source',
        lambda spec, _context=None: ('compiled-reconcile', spec),
    )

    assert _orchestration.build_hot_path_reconcile_compiled_source() == (
        'compiled-reconcile',
        fake_spec,
    )


def test_build_hot_path_reconcile_airflow_projection_bundle_routes_compiled_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}
    fake_compiled = object()
    step_runner = object()

    monkeypatch.setattr(
        _projections,
        '_run_hot_path_reconcile_step',
        step_runner,
    )

    def _fake_build_hot_path_reconcile_compiled_source(**kwargs: object) -> object:
        calls['build_kwargs'] = dict(kwargs)
        return fake_compiled

    monkeypatch.setattr(
        _projections,
        'build_hot_path_reconcile_compiled_source',
        _fake_build_hot_path_reconcile_compiled_source,
    )

    def _fake_build_airflow_projection_bundle(
        source: object, *, task_factory: object, include_dag: object = True
    ) -> str:
        calls['projection_call'] = {
            'source': source,
            'include_dag': include_dag,
            'task_payload': task_factory(fake_compiled, TestNamespace(name='reconcile')),
        }
        return 'airflow-bundle'

    monkeypatch.setattr(
        _projections,
        'build_airflow_projection_bundle',
        _fake_build_airflow_projection_bundle,
    )

    assert _projections.build_hot_path_reconcile_airflow_projection_bundle() == 'airflow-bundle'
    assert calls['projection_call'] == {
        'source': fake_compiled,
        'include_dag': True,
        'task_payload': {
            'python_callable': step_runner,
            'op_kwargs': {'step_name': 'reconcile'},
        },
    }


def test_build_hot_path_l1_skeleton_dagster_projection_bundle_routes_compiled_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}
    fake_compiled = object()

    def _fake_build_hot_path_l1_skeleton_compiled_source(**kwargs: object) -> object:
        calls['build_kwargs'] = dict(kwargs)
        return fake_compiled

    def _fake_build_dagster_projection_bundle(
        source: object, *, include_job: object = False
    ) -> str:
        calls['projection_call'] = {'source': source, 'include_job': include_job}
        return 'dagster-bundle'

    monkeypatch.setattr(
        _projections,
        'build_hot_path_l1_skeleton_compiled_source',
        _fake_build_hot_path_l1_skeleton_compiled_source,
    )
    monkeypatch.setattr(
        _projections,
        'build_dagster_projection_bundle',
        _fake_build_dagster_projection_bundle,
    )

    assert (
        _projections.build_hot_path_l1_skeleton_dagster_projection_bundle(include_job=True)
        == 'dagster-bundle'
    )
    assert calls['projection_call'] == {'source': fake_compiled, 'include_job': True}
