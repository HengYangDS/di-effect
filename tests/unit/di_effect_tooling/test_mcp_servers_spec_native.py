"""Tests for di_effect_tooling.mcp.servers.spec_native."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.mcp.servers.spec_native as module

# ============================================================================
# Tests
# ============================================================================


def test_spec_bridge_status_marks_shared_local_openspec_available(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'REPO_PATHS', SimpleNamespace(root=Path(tmp_path)))
    monkeypatch.setattr(module, '_append_tool_event', lambda **_kwargs: None)
    monkeypatch.setattr(
        module,
        'resolve_local_openspec_command',
        lambda: ['C:/tools/openspec.cmd'],
    )
    monkeypatch.setattr(
        module,
        '_resolve_openspec_npx_command',
        lambda: ['C:/tools/npx.cmd', '--yes', '@fission-ai/openspec'],
    )

    status = module.spec_bridge_status()

    assert status['executables']['openspec'] is True
    assert status['executables']['npx'] is True


def test_run_openspec_command_uses_shared_local_candidate_before_npx(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        module,
        'resolve_local_openspec_command',
        lambda: ['/usr/bin/pwsh', '-NoProfile', '-File', '/tmp/openspec.ps1'],
    )
    monkeypatch.setattr(
        module,
        '_resolve_openspec_npx_command',
        lambda: ['C:/tools/npx.cmd', '--yes', '@fission-ai/openspec'],
    )

    def _fake_run_candidates(*, tool, candidates, timeout_seconds):
        captured['tool'] = tool
        captured['candidates'] = candidates
        captured['timeout_seconds'] = timeout_seconds
        return {'ok': True}

    monkeypatch.setattr(module, '_run_candidates', _fake_run_candidates)

    payload = module._run_openspec_command(  # noqa: SLF001
        args=['--version'],
        timeout_seconds=12,
    )

    assert captured['tool'] == 'openspec'
    assert captured['timeout_seconds'] == 12
    assert captured['candidates'][0] == [
        '/usr/bin/pwsh',
        '-NoProfile',
        '-File',
        '/tmp/openspec.ps1',
        '--version',
    ]
    assert captured['candidates'][1] == [
        'C:/tools/npx.cmd',
        '--yes',
        '@fission-ai/openspec',
        '--version',
    ]
    assert payload == {'ok': True}


def test_run_openspec_command_falls_back_to_npx_when_local_resolution_missing(monkeypatch):
    captured = {}
    monkeypatch.setattr(module, 'resolve_local_openspec_command', lambda: None)
    monkeypatch.setattr(
        module,
        '_resolve_openspec_npx_command',
        lambda: ['C:/tools/npx.cmd', '--yes', '@fission-ai/openspec'],
    )

    def _fake_run_candidates(*, tool, candidates, timeout_seconds):
        captured['candidates'] = candidates
        return {'ok': True}

    monkeypatch.setattr(module, '_run_candidates', _fake_run_candidates)

    payload = module._run_openspec_command(  # noqa: SLF001
        args=['list'],
        timeout_seconds=8,
    )

    assert captured['candidates'] == [['C:/tools/npx.cmd', '--yes', '@fission-ai/openspec', 'list']]
    assert payload == {'ok': True}
