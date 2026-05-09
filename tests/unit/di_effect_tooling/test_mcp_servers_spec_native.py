"""Tests for di_effect_tooling.mcp.servers.spec_native."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.mcp.servers.spec_native as module
from tests._namespace import TestNamespace
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_spec_bridge_status_blocks_on_server_checkout_drift(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    blocked = {'ok': False, 'blocked': True, 'message': 'stale server'}
    monkeypatch.setattr(
        module,
        'server_repo_paths_checkout_drift_payload',
        lambda **_kwargs: blocked,
    )
    monkeypatch.setattr(
        module,
        'resolve_local_openspec_command',
        lambda: (_ for _ in ()).throw(AssertionError('resolver must not run')),
    )

    assert module.spec_bridge_status() == blocked


def test_spec_command_tools_block_on_server_checkout_drift(monkeypatch: pytest.MonkeyPatch) -> None:
    blocked = {'ok': False, 'blocked': True, 'message': 'stale server'}
    monkeypatch.setattr(
        module,
        'server_repo_paths_checkout_drift_payload',
        lambda **_kwargs: blocked,
    )
    monkeypatch.setattr(
        module,
        '_run_openspec_command',
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError('openspec must not run')),
    )
    monkeypatch.setattr(
        module,
        '_run_command',
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError('probe must not run')),
    )

    assert module.openspec(['list']) == blocked
    assert module.spec_toolchain_probe() == blocked


def test_spec_bridge_status_marks_shared_local_openspec_available(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'REPO_PATHS', TestNamespace(root=Path(tmp_path)))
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


def test_run_openspec_command_uses_shared_local_candidate_before_npx(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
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

    def _fake_run_candidates(
        *, tool: object, candidates: object, timeout_seconds: object
    ) -> object:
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


def test_run_openspec_command_falls_back_to_npx_when_local_resolution_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = {}
    monkeypatch.setattr(module, 'resolve_local_openspec_command', lambda: None)
    monkeypatch.setattr(
        module,
        '_resolve_openspec_npx_command',
        lambda: ['C:/tools/npx.cmd', '--yes', '@fission-ai/openspec'],
    )

    def _fake_run_candidates(
        *, tool: object, candidates: object, timeout_seconds: object
    ) -> object:
        captured['candidates'] = candidates
        return {'ok': True}

    monkeypatch.setattr(module, '_run_candidates', _fake_run_candidates)

    payload = module._run_openspec_command(  # noqa: SLF001
        args=['list'],
        timeout_seconds=8,
    )

    assert captured['candidates'] == [['C:/tools/npx.cmd', '--yes', '@fission-ai/openspec', 'list']]
    assert payload == {'ok': True}


def test_run_command_uses_runtime_pythonpath_authority(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(module, 'REPO_PATHS', TestNamespace(root=Path(tmp_path)))
    monkeypatch.setattr(module, '_append_tool_event', lambda **_kwargs: None)
    monkeypatch.setattr(
        module,
        'apply_pythonpath',
        lambda **kwargs: {'PYTHONPATH': 'CANONICAL', 'ROOT': str(kwargs['root'])},
    )

    def _fake_run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['command'] = list(command)
        captured['kwargs'] = dict(kwargs)
        return command_result(stdout='ok')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    payload = module._run_command(  # noqa: SLF001
        tool='openspec',
        command=['openspec', '--version'],
        timeout_seconds=15,
    )

    assert payload['ok'] is True
    assert captured['command'] == ['openspec', '--version']
    assert captured['kwargs']['env'] == {
        'PYTHONPATH': 'CANONICAL',
        'ROOT': str(Path(tmp_path)),
    }
    assert captured['kwargs']['cwd'] == Path(tmp_path)


def test_append_tool_event_uses_shared_helper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}
    monkeypatch.setattr(module, 'REPO_PATHS', TestNamespace(root=Path(tmp_path)))

    def _fake_append_jsonl_mapping_path(path: object, payload: object, **kwargs: object) -> object:  # noqa: ANN001
        calls['path'] = path
        calls['payload'] = dict(payload)
        calls['kwargs'] = dict(kwargs)
        return path

    monkeypatch.setattr(module, 'append_jsonl_mapping_path', _fake_append_jsonl_mapping_path)

    module._append_tool_event(event='mcp_tool_invocation', payload={'ok': True})  # noqa: SLF001

    assert calls['path'] == (tmp_path / module.DEFAULT_EVENT_LOG).resolve()
    assert calls['kwargs'] == {}
    assert calls['payload']['event'] == 'mcp_tool_invocation'
    assert calls['payload']['server'] == module.APP_NAME
    assert calls['payload']['ok'] is True
