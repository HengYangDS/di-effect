"""Tests for package-owned Dagster workflow repository."""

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


def _dagster_workflow_root(root: Path) -> Path:
    """Return package-owned Dagster workflow root."""
    return (
        root
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'tools'
        / 'dagster'
        / 'workflows'
    )


# ============================================================================
# Tests
# ============================================================================


def test_repo_builds_definitions_through_projection_bundles(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    build_calls = {}

    class FakeDefinitions:
        def __init__(self, jobs: object = (), schedules: object = ()) -> None:
            self.jobs = jobs
            self.schedules = schedules

        @classmethod
        def merge(cls, *definitions: object) -> object:
            merged_jobs = []
            merged_schedules = []
            for definition in definitions:
                merged_jobs.extend(list(definition.jobs))
                merged_schedules.extend(list(definition.schedules))
            return cls(jobs=merged_jobs, schedules=merged_schedules)

    class FakeBundle:
        def __init__(self, definitions: object) -> None:
            self._definitions = definitions

        def projection(self, name: object) -> object:
            assert name == 'definitions'
            return self._definitions

    fake_quant_module = module_double(
        'examples.data_platform.quant._daily_factor_pipeline._projections'
    )
    fake_hot_path_module = module_double('examples.data_platform.hot_path._projections')

    def _fake_build_quant_daily_dagster_projection_bundle(**kwargs: object) -> object:
        build_calls['quant_kwargs'] = dict(kwargs)
        return FakeBundle(
            FakeDefinitions(
                jobs=[{'job_name': 'quant_daily_demo'}],
                schedules=['quant_daily_demo_schedule'],
            )
        )

    def _fake_build_hot_path_l1_skeleton_dagster_projection_bundle(**kwargs: object) -> object:
        build_calls['hot_path_kwargs'] = dict(kwargs)
        return FakeBundle(
            FakeDefinitions(
                jobs=[{'job_name': 'hot_path_l1_skeleton'}],
                schedules=['hot_path_l1_skeleton_schedule'],
            )
        )

    fake_quant_module.build_quant_daily_dagster_projection_bundle = (
        _fake_build_quant_daily_dagster_projection_bundle
    )
    fake_hot_path_module.build_hot_path_l1_skeleton_dagster_projection_bundle = (
        _fake_build_hot_path_l1_skeleton_dagster_projection_bundle
    )
    monkeypatch.setitem(
        sys.modules,
        'examples.data_platform.quant._daily_factor_pipeline._projections',
        fake_quant_module,
    )
    monkeypatch.setitem(
        sys.modules, 'examples.data_platform.hot_path._projections', fake_hot_path_module
    )

    module = _import_fresh('di_effect_tooling.tools.dagster.workflows.repository')

    assert (
        build_calls['hot_path_kwargs']['data_map_path']
        .as_posix()
        .endswith('var/tools/data_map/data_map.json')
    )
    assert module.defs.jobs == [
        {'job_name': 'quant_daily_demo'},
        {'job_name': 'hot_path_l1_skeleton'},
    ]
    assert module.defs.schedules == [
        'quant_daily_demo_schedule',
        'hot_path_l1_skeleton_schedule',
    ]


def test_dagster_workflows_do_not_hand_roll_provider_primitives() -> None:
    root = repository_root()
    offenders = []
    forbidden = (
        'from dagster import',
        'import dagster',
        'DagsterAdapter(',
        'GraphDefinition',
        'DependencyDefinition',
        'from di_effect_data.pipeline.dsl.steps import',
        '@step(',
    )

    for path in sorted(_dagster_workflow_root(root).rglob('*.py')):
        if path.name == '__init__.py':
            continue
        text = path.read_text(encoding='utf-8')
        if any(token in text for token in forbidden):
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []


def test_dagster_workflows_delegate_through_compiled_projection_surfaces() -> None:
    root = repository_root()

    for path in sorted(_dagster_workflow_root(root).rglob('*.py')):
        if path.name == '__init__.py':
            continue
        text = path.read_text(encoding='utf-8')
        assert 'compiled_source(' in text or '_projection_bundle(' in text
        assert '.export(spec' not in text
