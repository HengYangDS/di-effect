"""Tests for package-owned Prefect quant-daily flow projection."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
from pathlib import Path

import pytest

from tests._factories import repository_root
from tests._namespace import TestNamespace
from tests._namespace import module_double

# ============================================================================
# Private Helpers
# ============================================================================


def _import_fresh(module_name: str) -> object:
    """Import a module after clearing any cached instance."""
    sys.modules.pop(module_name, None)
    return importlib.import_module(module_name)


# ============================================================================
# Tests
# ============================================================================


def test_quant_daily_flow_builds_through_prefect_adapter(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}
    fake_deployment = {'name': 'quant_daily_deployment'}
    fake_example = module_double('examples.data_platform.quant._daily_factor_pipeline._projections')

    import di_effect_orchestration.runtime.providers.dependencies as dependencies_module

    monkeypatch.setattr(dependencies_module, 'provider_available', lambda *_args, **_kwargs: True)

    def fake_flow() -> str:
        calls['flow_called'] = True
        return 'flow-result'

    def _fake_build_quant_daily_prefect_projection_bundle(**kwargs: object) -> object:
        calls['build_kwargs'] = dict(kwargs)
        return TestNamespace(
            projection=lambda name: {'deployment': fake_deployment, 'flow': fake_flow}[name]
        )

    fake_example.build_quant_daily_prefect_projection_bundle = (
        _fake_build_quant_daily_prefect_projection_bundle
    )
    monkeypatch.setitem(
        sys.modules,
        'examples.data_platform.quant._daily_factor_pipeline._projections',
        fake_example,
    )

    module = _import_fresh('di_effect_tooling.tools.prefect.workflows.quant_daily.flow')

    assert module.quant_daily_deployment is fake_deployment
    assert module.quant_daily_flow() == 'flow-result'
    assert calls['flow_called'] is True
    assert calls['build_kwargs']['trade_date'] == '2026-01-02'
    assert calls['build_kwargs']['include_flow'] is True


def test_quant_daily_flow_falls_back_when_prefect_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {}
    fake_deployment = {'name': 'quant_daily_deployment'}
    fake_example = module_double('examples.data_platform.quant._daily_factor_pipeline._projections')

    import di_effect_orchestration.runtime.providers.dependencies as dependencies_module

    monkeypatch.setattr(dependencies_module, 'provider_available', lambda *_args, **_kwargs: False)

    def _fake_build_quant_daily_prefect_projection_bundle(**kwargs: object) -> object:
        calls['build_kwargs'] = dict(kwargs)
        return TestNamespace(projection=lambda name: {'deployment': fake_deployment}[name])

    fake_example.build_quant_daily_prefect_projection_bundle = (
        _fake_build_quant_daily_prefect_projection_bundle
    )
    monkeypatch.setitem(
        sys.modules,
        'examples.data_platform.quant._daily_factor_pipeline._projections',
        fake_example,
    )

    module = _import_fresh('di_effect_tooling.tools.prefect.workflows.quant_daily.flow')

    assert module.quant_daily_deployment is fake_deployment
    assert calls['build_kwargs']['include_flow'] is False
    with pytest.raises(RuntimeError, match='prefect package is required'):
        module.quant_daily_flow()


def test_quant_daily_deploy_writes_registration_payload(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    fake_deployment = {
        'name': 'quant_daily_deployment',
        'flow_name': 'quant_daily',
        'work_pool': 'etl',
        'automation': {'event': 'quant.ready'},
    }
    fake_example = module_double('examples.data_platform.quant._daily_factor_pipeline._projections')

    import di_effect_orchestration.runtime.providers.dependencies as dependencies_module

    monkeypatch.setattr(dependencies_module, 'provider_available', lambda *_args, **_kwargs: False)

    def _fake_build_quant_daily_prefect_projection_bundle(**_kwargs: object) -> object:
        return TestNamespace(projection=lambda name: {'deployment': fake_deployment}[name])

    fake_example.build_quant_daily_prefect_projection_bundle = (
        _fake_build_quant_daily_prefect_projection_bundle
    )
    monkeypatch.setitem(
        sys.modules,
        'examples.data_platform.quant._daily_factor_pipeline._projections',
        fake_example,
    )

    module = _import_fresh('di_effect_tooling.tools.prefect.workflows.quant_daily.flow')
    output = tmp_path / 'registration.json'

    assert module.deploy_main(['--output', str(output)]) == 0
    text = output.read_text(encoding='utf-8')
    assert 'prefect.deployment.registration' in text
    assert 'quant.ready' in text


def test_tools_prefect_flow_shim_stays_deleted() -> None:
    root = repository_root()

    assert not any((root / 'tools' / 'prefect').rglob('quant_daily_*.py'))


def test_prefect_flow_owner_delegates_through_compiled_projection_surface() -> None:
    root = repository_root()
    owner = (
        root
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'tools'
        / 'prefect'
        / 'workflows'
        / 'quant_daily'
        / 'flow.py'
    )
    text = owner.read_text(encoding='utf-8')

    assert 'build_quant_daily_prefect_projection_bundle(' in text
    assert 'from prefect import' not in text
    assert '@flow' not in text
    assert '@task' not in text
    assert '.export(spec' not in text
