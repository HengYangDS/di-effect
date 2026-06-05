"""Tests for package-owned Airflow workflow projections."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
from pathlib import Path

import pytest

from tests._factories import repository_root
from tests._namespace import module_double

# ============================================================================
# Private Helpers
# ============================================================================


def _import_fresh(module_name: str) -> object:
    """Import a module after clearing any cached instance."""
    sys.modules.pop(module_name, None)
    return importlib.import_module(module_name)


def _airflow_workflow_root(root: Path) -> Path:
    """Return package-owned Airflow workflow root."""
    return (
        root
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'tools'
        / 'airflow'
        / 'workflows'
    )


# ============================================================================
# Tests
# ============================================================================


def test_quant_daily_dag_builds_through_projection_bundle(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}
    fake_projection_module = module_double(
        'examples.data_platform.quant._daily_factor_pipeline._projections'
    )

    class FakeBundle:
        def projection(self, name: object) -> object:
            calls['projection_name'] = name
            return {'dag_id': 'quant_daily'}

    def _fake_build_quant_daily_airflow_projection_bundle(**kwargs: object) -> object:
        calls['build_kwargs'] = dict(kwargs)
        return FakeBundle()

    fake_projection_module.build_quant_daily_airflow_projection_bundle = (
        _fake_build_quant_daily_airflow_projection_bundle
    )
    monkeypatch.setitem(
        sys.modules,
        'examples.data_platform.quant._daily_factor_pipeline._projections',
        fake_projection_module,
    )

    module = _import_fresh('di_effect_tooling.tools.airflow.workflows.quant_daily.dag')

    assert module.dag == {'dag_id': 'quant_daily'}
    assert calls['projection_name'] == 'dag'
    assert calls['build_kwargs'] == {}


def test_hot_path_reconcile_dag_builds_through_projection_bundle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}
    fake_projection_module = module_double('examples.data_platform.hot_path._projections')

    class FakeBundle:
        def projection(self, name: object) -> object:
            calls['projection_name'] = name
            return {'dag_id': 'hot_path_reconcile', 'schedule': '0 3 * * *'}

    def _fake_build_hot_path_reconcile_airflow_projection_bundle(**kwargs: object) -> object:
        calls['build_kwargs'] = dict(kwargs)
        return FakeBundle()

    fake_projection_module.build_hot_path_reconcile_airflow_projection_bundle = (
        _fake_build_hot_path_reconcile_airflow_projection_bundle
    )

    monkeypatch.setitem(
        sys.modules, 'examples.data_platform.hot_path._projections', fake_projection_module
    )

    module = _import_fresh('di_effect_tooling.tools.airflow.workflows.hot_path_reconcile.dag')

    assert module.dag == {'dag_id': 'hot_path_reconcile', 'schedule': '0 3 * * *'}
    assert calls['projection_name'] == 'dag'
    assert (
        calls['build_kwargs']['data_map_path']
        .as_posix()
        .endswith('var/tools/data_map/data_map.json')
    )


def test_airflow_workflows_do_not_hand_roll_provider_primitives() -> None:
    root = repository_root()
    offenders = []
    forbidden = (
        'from airflow import',
        'import airflow',
        'PythonOperator',
        'AirflowAdapter(',
        'airflow.providers.',
        'python_callable',
        '_task_factory',
        'from di_effect_data.pipeline.dsl.steps import',
        '@step(',
    )

    for path in sorted(_airflow_workflow_root(root).rglob('*.py')):
        if path.name == '__init__.py':
            continue
        text = path.read_text(encoding='utf-8')
        if any(token in text for token in forbidden):
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []


def test_airflow_workflows_delegate_through_compiled_projection_surfaces() -> None:
    root = repository_root()

    for path in sorted(_airflow_workflow_root(root).rglob('*.py')):
        if path.name == '__init__.py':
            continue
        text = path.read_text(encoding='utf-8')
        assert 'compiled_source(' in text or '_projection_bundle(' in text
        assert '.export(spec' not in text
