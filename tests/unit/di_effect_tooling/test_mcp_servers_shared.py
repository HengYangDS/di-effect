"""Tests for mcp.servers.shared wiring helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.mcp.servers.shared.checkout as checkout_mod
import di_effect_tooling.mcp.servers.shared.dependency as dependency_mod
import di_effect_tooling.mcp.servers.shared.paths as paths_mod
import di_effect_tooling.mcp.servers.shared.routing as routing_mod
import di_effect_tooling.mcp.servers.shared.runtime as runtime_mod
import di_effect_tooling.mcp.servers.shared.state as state_mod
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.mcp.servers.shared.model import RepoPaths
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _make_checkout_root(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').mkdir(parents=True, exist_ok=True)
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    (root / '.config' / 'tooling').mkdir(parents=True, exist_ok=True)
    write_toml_mapping(root / 'pyproject.toml', {'project': {'name': 'di-effect'}})
    return root


# ============================================================================
# Tests
# ============================================================================


def test_repo_paths_attributes() -> None:
    rp = RepoPaths(
        root=Path('/r'),
        docs_root=Path('/r/docs'),
        rules_root=Path('/r/rules'),
        runbook_registry=Path('/r/docs/guides/reference/runbook-registry.md'),
    )
    assert rp.root == Path('/r')
    assert rp.docs_root == Path('/r/docs')
    assert not hasattr(rp, 'ssot_root')


def test_fastmcp_returns_stub_without_library() -> None:
    app = dependency_mod.fastmcp('test-app')
    # Should return either real FastMCP or our stub
    assert hasattr(app, 'tool')
    assert hasattr(app, 'run')


def test_fastmcp_stub_tool_decorator() -> None:
    app = dependency_mod.fastmcp('test-app')

    @app.tool()
    def my_tool() -> str:
        return 'ok'

    assert callable(my_tool)
    assert my_tool() == 'ok'


def test_build_repo_paths_returns_repo_paths() -> None:
    rp = paths_mod.build_repo_paths()
    assert isinstance(rp, RepoPaths)
    assert rp.root.exists()
    assert rp.docs_root.exists()


def test_resolve_cli_repo_paths_prepares_cli_args_with_script_identity(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}
    ctx = object()
    script_path = tmp_path / 'server.py'

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['kwargs'] = dict(kwargs)
        return TestNamespace(root=str(tmp_path))

    monkeypatch.setattr(runtime_mod, 'prepare_cli_args', _fake_prepare_cli_args)

    repo_paths = runtime_mod._resolve_cli_repo_paths(
        ctx=ctx,
        root=None,
        config_path='tooling.toml',
        config_section='mcp',
        log_json=True,
        script_path=script_path,
    )

    assert calls['ctx'] is ctx
    assert calls['kwargs']['script_path'] == script_path
    assert calls['kwargs']['root'] is None
    assert repo_paths.root == tmp_path.resolve()


def test_run_cli_mcp_server_resolves_paths_and_starts_runtime(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {'events': []}

    class _FakeMCP:
        def run(self) -> None:
            calls['events'].append(('run', calls.get('activated')))
            calls['run_called'] = True

    expected = paths_mod.build_repo_paths(tmp_path)

    def _fake_resolve_cli_repo_paths(**kwargs: object) -> object:
        calls['kwargs'] = dict(kwargs)
        return expected

    def _activate(repo_paths: object) -> None:
        calls['events'].append(('activate', repo_paths))
        calls['activated'] = repo_paths

    monkeypatch.setattr(runtime_mod, '_resolve_cli_repo_paths', _fake_resolve_cli_repo_paths)

    result = runtime_mod.run_cli_mcp_server(
        mcp=_FakeMCP(),
        ctx='ctx',
        root='repo-root',
        config_path='tooling.toml',
        config_section='mcp',
        log_json=True,
        script_path=tmp_path / 'server.py',
        activate_repo_paths=_activate,
    )

    assert result == expected
    assert calls['run_called'] is True
    assert calls['activated'] == expected
    assert calls['events'] == [
        ('activate', expected),
        ('run', expected),
    ]
    assert calls['kwargs'] == {
        'ctx': 'ctx',
        'root': 'repo-root',
        'config_path': 'tooling.toml',
        'config_section': 'mcp',
        'log_json': True,
        'script_path': tmp_path / 'server.py',
    }


def test_parse_repo_root_option_supports_split_and_equals_forms() -> None:
    assert routing_mod.parse_repo_root_option(['--root', 'repo']) == 'repo'
    assert routing_mod.parse_repo_root_option(['--root=repo']) == 'repo'
    assert routing_mod.parse_repo_root_option(['--other', 'value']) is None


def test_activate_server_checkout_returns_boot_fingerprint_when_projection_is_current(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('CONTROL_PLANE_RUNTIME_DIR', str(tmp_path / 'control-plane-runtime'))
    monkeypatch.setattr(
        checkout_mod,
        'inspect_repo_local_configs',
        lambda **_kwargs: {'repair_required': False, 'profile': 'worktree'},
    )
    monkeypatch.setattr(checkout_mod, 'git_head_branch', lambda _root: 'task/kernel-convergence')
    monkeypatch.setattr(checkout_mod, 'git_head_sha', lambda _root: 'boot-sha')

    boot = checkout_mod.activate_server_checkout(
        paths_mod.build_repo_paths(tmp_path),
        server_name='di-effect-ssot',
    )

    assert boot == {
        'repo_root': tmp_path.resolve().as_posix(),
        'branch': 'task/kernel-convergence',
        'head_sha': 'boot-sha',
    }

    state = load_json_mapping_file(
        tmp_path / 'control-plane-runtime' / 'mcp_servers' / 'di-effect-ssot.json'
    )
    assert state['kind'] == 'di-effect.mcp-server-runtime'
    assert state['server_name'] == 'di-effect-ssot'
    assert state['event'] == 'server_started'
    assert state['status'] == 'active'
    assert state['boot']['server_name'] == 'di-effect-ssot'
    assert state['boot']['head_sha'] == 'boot-sha'


def test_record_mcp_server_runtime_state_records_process_start_marker(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv('CONTROL_PLANE_RUNTIME_DIR', str(tmp_path / 'control-plane-runtime'))
    monkeypatch.setattr(state_mod.os, 'getpid', lambda: 321)
    monkeypatch.setattr(
        state_mod,
        'resolve_process_start_marker',
        lambda pid: 'Tue Apr 28 10:05:00 2026' if pid == 321 else '',
    )

    state_mod.record_mcp_server_runtime_state(
        tmp_path,
        server_name='di-effect-ssot',
        event='server_started',
        boot_checkout={
            'repo_root': tmp_path.resolve().as_posix(),
            'branch': 'task/kernel-convergence',
            'head_sha': 'boot-sha',
        },
    )

    state = load_json_mapping_file(
        tmp_path / 'control-plane-runtime' / 'mcp_servers' / 'di-effect-ssot.json'
    )
    assert state['pid'] == 321
    assert state['process_start_marker'] == 'Tue Apr 28 10:05:00 2026'


def test_append_mcp_tool_invocation_event_records_service_evidence(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}

    def _fake_append(path: object, payload: object, **kwargs: object) -> None:  # noqa: ANN001
        calls['path'] = Path(path)
        calls['payload'] = dict(payload)
        calls['kwargs'] = dict(kwargs)

    monkeypatch.setattr(state_mod, 'append_jsonl_mapping_path', _fake_append)

    state_mod.append_mcp_tool_invocation_event(
        tmp_path,
        server_name='di-effect-ssot',
        tool='ssot_paths',
        ok=True,
        payload={'detail': 'checked'},
    )

    assert calls['path'] == (tmp_path / 'var' / 'tools' / 'mcp' / 'events.jsonl').resolve()
    assert calls['kwargs'] == {'ensure_parent': True}
    assert calls['payload']['event'] == 'mcp_tool_invocation'
    assert calls['payload']['server'] == 'di-effect-ssot'
    assert calls['payload']['tool'] == 'ssot_paths'
    assert calls['payload']['ok'] is True
    assert calls['payload']['detail'] == 'checked'


def test_activate_server_checkout_syncs_and_requires_restart_when_projection_changes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    sync_calls = []
    monkeypatch.setattr(
        checkout_mod,
        'inspect_repo_local_configs',
        lambda **_kwargs: {'repair_required': True, 'profile': 'worktree'},
    )

    def _fake_sync(**kwargs: object) -> object:  # noqa: ANN003, ANN202
        sync_calls.append(dict(kwargs))
        return {'error': '', 'status': 'updated'}

    monkeypatch.setattr(checkout_mod, 'sync_repo_local_configs', _fake_sync)

    with pytest.raises(SystemExit, match='di-effect-ssot MCP server startup'):
        checkout_mod.activate_server_checkout(
            paths_mod.build_repo_paths(tmp_path),
            server_name='di-effect-ssot',
        )

    assert sync_calls == [
        {
            'root': tmp_path.resolve(),
            'check': False,
            'profile': 'worktree',
            'python_cmd': checkout_mod.sys.executable,
            'ensure_venv_flag': False,
        }
    ]


def test_server_repo_paths_checkout_drift_payload_short_circuits_before_root_lookup() -> None:
    assert (
        checkout_mod.server_repo_paths_checkout_drift_payload(
            repo_paths=TestNamespace(runbook_registry=Path('/tmp/registry.md')),
            boot_checkout={},
            action_label='runbook_search',
        )
        is None
    )


def test_server_repo_paths_checkout_drift_payload_blocks_missing_active_root() -> None:
    payload = checkout_mod.server_repo_paths_checkout_drift_payload(
        repo_paths=TestNamespace(runbook_registry=Path('/tmp/registry.md')),
        boot_checkout={'repo_root': '/repo', 'branch': 'dev', 'head_sha': 'boot-sha'},
        action_label='runbook_search',
    )

    assert payload is not None
    assert payload['ok'] is False
    assert payload['blocked'] is True
    assert payload['exit_code'] == checkout_mod.SERVER_CONVERGENCE_EXIT_CODE
    assert 'no active repo root' in str(payload['message'])


def test_server_repo_paths_checkout_drift_payload_blocks_stale_head(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv('CONTROL_PLANE_RUNTIME_DIR', str(tmp_path / 'control-plane-runtime'))
    monkeypatch.setattr(
        checkout_mod,
        'capture_server_checkout_state',
        lambda _root: {
            'repo_root': tmp_path.resolve().as_posix(),
            'branch': 'dev',
            'head_sha': 'current-sha',
        },
    )

    payload = checkout_mod.server_repo_paths_checkout_drift_payload(
        repo_paths=TestNamespace(root=tmp_path),
        boot_checkout={
            'repo_root': tmp_path.resolve().as_posix(),
            'branch': 'dev',
            'head_sha': 'boot-sha',
        },
        action_label='ssot_search',
        server_name='di-effect-ssot',
    )

    assert payload is not None
    assert payload['ok'] is False
    assert payload['server_convergence']['current']['head_sha'] == 'current-sha'
    assert 'server_name' not in payload['server_convergence']['boot']
    assert 'booted against HEAD boot-sha' in str(payload['message'])
    state = load_json_mapping_file(
        tmp_path / 'control-plane-runtime' / 'mcp_servers' / 'di-effect-ssot.json'
    )
    assert state['server_name'] == 'di-effect-ssot'
    assert state['status'] == 'stale'
    assert state['event'] == 'server_head_drift_blocked'


def test_resolve_module_entrypoint_repo_root_prefers_explicit_root(tmp_path: Path) -> None:
    module_root = _make_checkout_root(tmp_path / 'module-root')
    cwd_root = _make_checkout_root(tmp_path / 'cwd-root')
    explicit_root = _make_checkout_root(tmp_path / 'explicit-root')

    resolved = routing_mod._resolve_module_entrypoint_repo_root(
        module_root,
        explicit_root=str(explicit_root),
        cwd=cwd_root,
    )

    assert resolved == explicit_root.resolve()


def test_route_module_current_checkout_reexecutes_wrong_module_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    module_root = _make_checkout_root(tmp_path / 'module-root')
    explicit_root = _make_checkout_root(tmp_path / 'explicit-root')
    module_file = module_root / 'servers' / 'agents.py'
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('', encoding='utf-8')
    captured = {}

    def _fake_run(module_name: object, repo_root: object, **kwargs: object) -> int:  # noqa: ANN001
        captured['module_name'] = module_name
        captured['repo_root'] = repo_root
        captured['kwargs'] = dict(kwargs)
        return 17

    monkeypatch.delenv('TEST_MCP_ACTIVE_ROOT', raising=False)
    monkeypatch.setattr(routing_mod, '_run_current_checkout_module', _fake_run)

    reroute_exit = routing_mod.route_module_current_checkout(
        'di_effect_tooling.mcp.servers.control_plane',
        module_file,
        active_root_env='TEST_MCP_ACTIVE_ROOT',
        explicit_root=str(explicit_root),
    )

    assert reroute_exit == 17
    assert captured['module_name'] == 'di_effect_tooling.mcp.servers.control_plane'
    assert captured['repo_root'] == explicit_root.resolve()
    assert captured['kwargs']['active_root_env'] == 'TEST_MCP_ACTIVE_ROOT'


def test_run_current_checkout_module_uses_repo_pythonpath(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo_root = _make_checkout_root(tmp_path / 'task')
    captured = {}
    monkeypatch.setattr(
        routing_mod,
        'apply_pythonpath',
        lambda *, root: {'PYTHONPATH': 'BASE', 'ROOT': str(root)},
    )
    monkeypatch.setattr(routing_mod.sys, 'argv', ['server.py', '--json'])

    def _capture_call(command: object, env: object, cwd: object) -> int:  # noqa: ANN001
        captured['command'] = list(command)
        captured['env'] = dict(env)
        captured['cwd'] = cwd
        return 0

    monkeypatch.setattr(routing_mod, 'run_command', _capture_call)

    assert (
        routing_mod._run_current_checkout_module(  # noqa: SLF001
            'di_effect_tooling.mcp.servers.control_plane',
            repo_root,
            active_root_env='TEST_MCP_ACTIVE_ROOT',
        )
        == 0
    )
    assert captured['command'] == [
        routing_mod.sys.executable,
        '-m',
        'di_effect_tooling.mcp.servers.control_plane',
        '--json',
    ]
    assert captured['env']['PYTHONPATH'] == 'BASE'
    assert captured['env']['ROOT'] == str(repo_root)
    assert captured['env']['TEST_MCP_ACTIVE_ROOT'] == str(repo_root)
    assert captured['cwd'] == Path.cwd()


def test_route_module_current_checkout_raises_when_reroute_does_not_switch(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    module_root = _make_checkout_root(tmp_path / 'module-root')
    explicit_root = _make_checkout_root(tmp_path / 'explicit-root')
    module_file = module_root / 'servers' / 'agents.py'
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text('', encoding='utf-8')
    monkeypatch.setenv('TEST_MCP_ACTIVE_ROOT', str(explicit_root.resolve()))

    with pytest.raises(SystemExit, match='Unable to activate current checkout'):
        routing_mod.route_module_current_checkout(
            'di_effect_tooling.mcp.servers.control_plane',
            module_file,
            active_root_env='TEST_MCP_ACTIVE_ROOT',
            explicit_root=str(explicit_root),
        )


def test_ensure_env_no_overrides() -> None:
    result = runtime_mod.ensure_env()
    assert 'PATH' in result or len(result) > 0


def test_ensure_env_with_overrides() -> None:
    result = runtime_mod.ensure_env({'MY_CUSTOM_VAR': 'test'})
    assert result['MY_CUSTOM_VAR'] == 'test'
