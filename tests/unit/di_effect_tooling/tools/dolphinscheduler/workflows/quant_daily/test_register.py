"""Tests for DolphinScheduler quant-daily registration command."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.tools.dolphinscheduler.workflows.quant_daily.register as module
from tests._factories import repository_root
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_main_registers_definition_through_adapter(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}

    class FakeBundle:
        source = TestNamespace(plan=TestNamespace(name='a_share_daily_e2e'))

        def projection(self, name: object) -> object:
            calls['projection_name'] = name
            return {
                'name': self.source.plan.name,
                'description': '',
                'globalParams': '[]',
                'locations': '[]',
                'timeout': 0,
                'taskRelationJson': '[]',
                'taskDefinitionJson': '[]',
                'executionType': 'PARALLEL',
            }

    class FakeClient:
        def __init__(self, *, base_url: object, username: object, password: object) -> None:
            calls['client_init'] = {
                'base_url': base_url,
                'username': username,
                'password': password,
            }

        def register_definition(self, **kwargs: object) -> object:
            calls['register_kwargs'] = dict(kwargs)
            return {'project_code': 42, 'process_code': 314, 'start': None}

    monkeypatch.setenv('DOLPHINSCHEDULER_BASE_URL', 'http://localhost:12345')
    monkeypatch.setenv('DOLPHINSCHEDULER_USER', 'admin')
    monkeypatch.setenv('DOLPHINSCHEDULER_PASSWORD', 'secret')
    monkeypatch.setenv('DOLPHINSCHEDULER_AUTO_START', '0')
    monkeypatch.setattr(
        module,
        'build_quant_daily_dolphinscheduler_projection_bundle',
        lambda **_kwargs: FakeBundle(),
    )
    monkeypatch.setattr(module, 'DolphinSchedulerControlClient', FakeClient)
    monkeypatch.setattr(
        module, 'emit_line', lambda *args, **kwargs: calls.setdefault('emit', (args, kwargs))
    )

    code = module.main([])

    assert code == 0
    assert calls['projection_name'] == 'definition'
    assert calls['register_kwargs']['process_name'] == 'a_share_daily_e2e'
    assert calls['register_kwargs']['auto_start'] is False
    assert calls['client_init']['base_url'] == 'http://localhost:12345'


def test_dolphinscheduler_register_does_not_build_raw_task_graphs() -> None:
    root = repository_root()
    text = (
        root
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'tools'
        / 'dolphinscheduler'
        / 'workflows'
        / 'quant_daily'
        / 'register.py'
    ).read_text(encoding='utf-8')

    assert 'build_quant_daily_dolphinscheduler_projection_bundle(' in text
    assert 'DolphinSchedulerControlClient' in text
    assert "'tasks':" not in text
