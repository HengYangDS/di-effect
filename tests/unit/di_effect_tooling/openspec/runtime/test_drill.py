"""Tests for OpenSpec full-chain drill runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.openspec.runtime.drill as module
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _Result:
    returncode: int = 0
    stdout: str = ''
    stderr: str = ''


# ============================================================================
# Tests
# ============================================================================


def test_collect_drill_report_marks_pass_when_steps_pass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(module, 'resolve_strict_openspec_command', lambda: ['openspec'])
    monkeypatch.setattr(
        module,
        'spec_bridge_status',
        lambda: {'repo_root': tmp_path.as_posix(), 'executables': {'openspec': True}},
    )
    monkeypatch.setattr(
        module, 'activation_contract_snapshot', lambda root: {'ok': True, 'paths': {}}
    )

    def fake_run_command(
        command: object, cwd: object, capture_output: object, check: object, timeout: object
    ) -> object:
        if 'smoke' in command:
            return _Result(returncode=0, stdout='[{"name":"openspec","ok":true}]', stderr='')
        return _Result(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(module, 'run_command', fake_run_command)

    payload = module.collect_drill_report(
        tmp_path,
        output_json='var/artifacts/openspec/full_chain_drill.test.json',
        output_markdown='var/artifacts/openspec/full_chain_drill.test.md',
        timeout_seconds=30,
        continue_on_failure=True,
    )

    rendered = module.render_markdown(payload)

    assert payload['summary']['status'] == 'pass'
    assert payload['summary']['required_failures'] == 0
    assert payload['activation_contract']['ok'] is True
    assert (tmp_path / payload['artifacts']['mcp_smoke_json']).is_file()
    assert (tmp_path / payload['artifacts']['runtime_contract_json']).is_file()
    assert 'OpenSpec Full-Chain Drill' in rendered
    assert '## Steps' in rendered
    assert 'MCP smoke JSON' in rendered


def test_collect_drill_report_returns_blocked_when_required_step_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(module, 'resolve_strict_openspec_command', lambda: ['openspec'])
    monkeypatch.setattr(
        module,
        'spec_bridge_status',
        lambda: {'repo_root': tmp_path.as_posix(), 'executables': {'openspec': False}},
    )
    monkeypatch.setattr(
        module, 'activation_contract_snapshot', lambda root: {'ok': True, 'paths': {}}
    )

    calls = {'count': 0}

    def fake_run_command(
        command: object, cwd: object, capture_output: object, check: object, timeout: object
    ) -> object:
        calls['count'] += 1
        if calls['count'] == 1:
            return _Result(returncode=1, stdout='', stderr='boom')
        return _Result(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(module, 'run_command', fake_run_command)

    payload = module.collect_drill_report(
        tmp_path,
        output_json='var/artifacts/openspec/full_chain_drill.test.json',
        output_markdown='var/artifacts/openspec/full_chain_drill.test.md',
        timeout_seconds=30,
        continue_on_failure=False,
    )

    assert payload['summary']['status'] == 'blocked'
    assert payload['summary']['required_failures'] == 1


def test_build_steps_use_work_tracking_default_mcp_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'resolve_strict_openspec_command', lambda: ['openspec'])
    monkeypatch.setattr(module, 'OPENSPEC_DRILL_MCP_PROFILE', 'policy-profile')

    steps = module.build_steps(
        routing_json='routing.json',
        routing_markdown='routing.md',
        mcp_smoke_json='mcp_smoke.json',
        container_mcp_smoke_json='container_mcp_smoke.json',
        runtime_contract_json='runtime_contract.json',
        probe_json='probe.json',
    )

    render_step = next(step for step in steps if step['label'] == 'mcp render openspec')
    validate_step = next(step for step in steps if step['label'] == 'mcp validate profile render')
    spec_delta_step = next(step for step in steps if step['label'] == 'check_spec_deltas')
    routing_step = next(step for step in steps if step['label'] == 'routing_signals')

    for profile_step in (render_step, validate_step):
        profile_index = profile_step['command'].index('--profile') + 1
        assert profile_step['command'][profile_index] == 'policy-profile'
    assert 'repo openspec check spec-deltas' in ' '.join(spec_delta_step['command'])
    assert 'repo openspec routing-signals' in ' '.join(routing_step['command'])


def test_resolve_strict_openspec_command_uses_shared_resolution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed = {'strict_powershell_host': None}

    def _fake_resolve_openspec_command(*, strict_powershell_host: object) -> object:
        observed['strict_powershell_host'] = strict_powershell_host
        return ['C:/tools/openspec.cmd']

    monkeypatch.setattr(module, 'resolve_openspec_command', _fake_resolve_openspec_command)

    assert module.resolve_strict_openspec_command() == ['C:/tools/openspec.cmd']
    assert observed['strict_powershell_host'] is True


def test_resolve_strict_openspec_command_propagates_shared_resolution_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _raise_runtime_error(*, strict_powershell_host: object) -> NoReturn:
        raise RuntimeError('Found openspec.ps1 but no PowerShell host is available on PATH.')

    monkeypatch.setattr(module, 'resolve_openspec_command', _raise_runtime_error)

    with pytest.raises(RuntimeError, match='no PowerShell host'):
        module.resolve_strict_openspec_command()
