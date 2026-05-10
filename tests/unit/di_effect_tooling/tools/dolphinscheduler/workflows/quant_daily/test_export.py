"""Tests for DolphinScheduler quant-daily export command."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.tools.dolphinscheduler.workflows.quant_daily.export as module
from tests._factories import capture_run_local_prepared_command
from tests._factories import repository_root
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_delegates_through_prepared_command(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}
    ctx = TestNamespace()

    monkeypatch.setattr(
        module,
        'run_local_prepared_command',
        capture_run_local_prepared_command(calls, return_code=19),
    )

    code = module.run(
        ctx=ctx,
        trade_date='2026-01-02',
        output='var/artifacts/dolphinscheduler/payload.json',
        base_url='http://localhost:12345',
        project_code='proj-code',
        token='token',
        config_path='tooling.toml',
        config_section='command.kernel',
        log_json=True,
    )

    assert code == 19
    assert calls['runner'] is module._run
    assert calls['payload']['ctx'] is ctx
    assert calls['payload']['config_path'] == 'tooling.toml'
    assert calls['payload']['config_section'] == 'command.kernel'
    assert calls['payload']['log_json'] is True
    assert calls['payload']['trade_date'] == '2026-01-02'
    assert calls['payload']['output'] == 'var/artifacts/dolphinscheduler/payload.json'
    assert calls['payload']['base_url'] == 'http://localhost:12345'
    assert calls['payload']['project_code'] == 'proj-code'
    assert calls['payload']['token'] == 'token'


def test_dolphinscheduler_package_command_does_not_use_retired_entrypoint() -> None:
    root = repository_root()
    offenders = []
    token = ''.join(('apply_', 'cli_', 'options('))
    command_root = (
        root
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'tools'
        / 'dolphinscheduler'
        / 'workflows'
    )

    for path in sorted(command_root.rglob('*.py')):
        if token in path.read_text(encoding='utf-8'):
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []


def test_run_exports_precompiled_source(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls = {}

    class FakeBundle:
        def __init__(self, *, has_payload: object) -> None:
            self._has_payload = has_payload

        def has_projection(self, name: object) -> object:
            calls.setdefault('has_projection_calls', []).append(name)
            return self._has_payload and name == 'payload'

        def projection(self, name: object) -> object:
            calls['projection_name'] = name
            return {'name': 'quant_daily', 'projection': name}

    def _fake_build_quant_daily_dolphinscheduler_projection_bundle(**kwargs: object) -> object:
        calls['build_kwargs'] = dict(kwargs)
        return FakeBundle(has_payload=True)

    monkeypatch.setattr(
        module,
        'build_quant_daily_dolphinscheduler_projection_bundle',
        _fake_build_quant_daily_dolphinscheduler_projection_bundle,
    )
    monkeypatch.setattr(
        module,
        'write_json_mapping',
        lambda path, payload, ensure_parent=True: calls.setdefault(
            'write', (path, payload, ensure_parent)
        ),
    )
    silence_emit_lines(monkeypatch, module)
    args = TestNamespace(
        trade_date='2026-01-02',
        output=str(tmp_path / 'payload.json'),
        base_url='http://localhost:12345',
        project_code='demo-project',
        token='demo-token',
    )

    code = module._run(args)

    assert code == 0
    assert calls['build_kwargs']['trade_date'] == '2026-01-02'
    assert calls['projection_name'] == 'payload'


def test_tools_dolphinscheduler_flows_delegate_through_compiled_projection_surfaces() -> None:
    root = repository_root()
    command_root = (
        root
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'tools'
        / 'dolphinscheduler'
        / 'workflows'
    )

    for path in sorted(command_root.rglob('*.py')):
        if path.name == '__init__.py':
            continue
        text = path.read_text(encoding='utf-8')
        assert 'compiled_source(' in text or '_projection_bundle(' in text
        assert '.export(spec' not in text
