"""Tests for di_effect_tooling.mcp.runtime.operations.smoke."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.mcp.runtime.operations.smoke.diagnostics as smoke_diagnostics_module
import di_effect_tooling.mcp.runtime.operations.smoke.run as smoke_module
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.model import McpRuntimeSpec
from di_effect_tooling.mcp.runtime.operations.smoke.run import _expand_env_value
from di_effect_tooling.mcp.runtime.operations.smoke.run import _is_ignorable_stdio_shutdown_error
from di_effect_tooling.mcp.runtime.operations.smoke.run import _normalize_argv
from di_effect_tooling.mcp.runtime.operations.smoke.run import _normalize_env
from di_effect_tooling.mcp.runtime.operations.smoke.run import _resolve_tool_calls
from di_effect_tooling.mcp.runtime.operations.smoke.run import _tool_result_reports_failure
from tests._namespace import TestNamespace

try:
    import anyio
except ModuleNotFoundError:
    anyio = None  # type: ignore[assignment]

# ============================================================================
# Private Helpers
# ============================================================================


class _FakeExceptionGroup(Exception):
    def __init__(self, message: str, exceptions: object) -> None:
        super().__init__(message)
        self.exceptions = tuple(exceptions)


_MISSING = object()


def _require_anyio() -> object:
    if anyio is None:
        pytest.skip('anyio is not installed in this portability lane')
    return anyio


def _runtime(**overrides: object) -> object:
    runtime_anyio = overrides.pop('anyio', _MISSING)
    if runtime_anyio is _MISSING:
        runtime_anyio = _require_anyio()
    runtime_kwargs = {
        'anyio': runtime_anyio,
        'client_session': None,
        'stdio_server_parameters': None,
        'stdio_client': None,
    }
    runtime_kwargs.update(overrides)
    return smoke_module._McpRuntimeDeps(**runtime_kwargs)  # noqa: SLF001


# ============================================================================
# Tests
# ============================================================================


def test_expand_env_value_supports_multiple_placeholder_styles(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv('MCP_TOKEN', 'abc123')
    rendered = _expand_env_value('${MCP_TOKEN}|$MCP_TOKEN|%MCP_TOKEN%|${MISSING}')
    assert rendered == 'abc123|abc123|abc123|${MISSING}'


def test_normalize_env_expands_placeholders(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('MCP_TOKEN', 'secret')
    env = _normalize_env({'TOKEN': '${MCP_TOKEN}', 'EMPTY': None})
    assert env == {'TOKEN': 'secret'}


def test_normalize_argv_expands_placeholders(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('MCP_URL', 'http://localhost:8080/mcp')
    argv = _normalize_argv(['mcp-remote', '${MCP_URL}', '--header', 'X:${MISSING}'])
    assert argv == ['mcp-remote', 'http://localhost:8080/mcp', '--header', 'X:${MISSING}']


def test_resolve_tool_calls_applies_runtime_override() -> None:
    spec = McpRuntimeSpec(
        mcp_version='mcp>=1.0.0',
        repo_packages=(),
        runtime_import_checks=(),
        runtime_attr_checks=(),
        default_server_names=(),
        default_timeout=20,
        doctor_optional_executables=('docker',),
        host_command_policy=McpRuntimeSpec.from_mapping(
            {
                'mcp_version': 'mcp>=1.0.0',
                'repo_packages': [],
                'runtime_import_checks': [],
                'runtime_attr_checks': [],
                'default_server_names': [],
                'default_timeout': 20,
                'doctor_optional_executables': ['docker'],
                'host_command_policy': {
                    'wrapper_commands': ['bunx', 'npx', 'npm', 'pnpm', 'yarn', 'yarnpkg'],
                    'windows_wrapper_suffix': '.cmd',
                    'windows_preserve_suffixes': ['.bat', '.cmd', '.com', '.exe', '.ps1'],
                    'posix_strip_suffixes': ['.bat', '.cmd'],
                },
                'smoke_tool_calls': [],
            }
        ).host_command_policy,
        smoke_tool_calls=(('di-effect-ssot', 'custom_ping', {'quick': True}),),
    )
    calls = _resolve_tool_calls(spec)
    assert calls['di-effect-ssot'] == ('custom_ping', {'quick': True})
    assert 'di-effect-runbook' not in calls


def test_tool_call_timeout_honors_tool_timeout_seconds() -> None:
    assert smoke_module._tool_call_timeout({'timeout_seconds': 60}, 20) == 60  # noqa: SLF001
    assert smoke_module._tool_call_timeout({'timeout_seconds': 5}, 20) == 20  # noqa: SLF001
    assert smoke_module._tool_call_timeout(None, 20) == 20  # noqa: SLF001


def test_server_smoke_timeout_includes_tool_call_budget() -> None:
    tool_calls = {'openspec': ('openspec', {'timeout_seconds': 60})}

    timeout = smoke_module._server_smoke_timeout('openspec', tool_calls, 20)  # noqa: SLF001

    assert timeout == 100


def test_server_smoke_timeout_without_tool_call_covers_init_and_list() -> None:
    timeout = smoke_module._server_smoke_timeout('openspec', {}, 20)  # noqa: SLF001

    assert timeout == 40


def test_tool_result_reports_json_ok_false_as_failure() -> None:
    assert _tool_result_reports_failure({'content': [{'text': '{"ok": false}'}]}) is True
    assert _tool_result_reports_failure({'structured_content': {'ok': False}}) is True
    assert _tool_result_reports_failure({'content': [{'text': '{"ok": true}'}]}) is False


def test_missing_mcp_dependency_message_names_python_and_missing_module() -> None:
    exc = ModuleNotFoundError("No module named 'mcp'", name='mcp')

    message = smoke_module._missing_mcp_dependency_message(exc)  # noqa: SLF001

    assert f'python={sys.executable}' in message
    assert 'missing=mcp' in message


def test_missing_mcp_runtime_shape_message_names_python() -> None:
    message = smoke_module._missing_mcp_runtime_shape_message()  # noqa: SLF001

    assert f'python={sys.executable}' in message
    assert 'required smoke client API' in message


def test_is_ignorable_stdio_shutdown_error_accepts_broken_resource_group() -> None:
    runtime_anyio = _require_anyio()
    exc = _FakeExceptionGroup('shutdown', [runtime_anyio.BrokenResourceError()])
    assert _is_ignorable_stdio_shutdown_error(exc, runtime=_runtime()) is True


def test_is_ignorable_stdio_shutdown_error_rejects_non_broken_resource() -> None:
    exc = _FakeExceptionGroup('shutdown', [RuntimeError('boom')])
    assert _is_ignorable_stdio_shutdown_error(exc, runtime=_runtime()) is False


def test_timeout_failure_detail_identifies_phase_and_log(tmp_path: Path) -> None:
    exc = _FakeExceptionGroup('timeout group', [TimeoutError()])
    errlog = tmp_path / 'mcp_smoke_openspec.log'

    message = smoke_module._timeout_failure_detail(  # noqa: SLF001
        'openspec',
        'call_tool openspec after 180s',
        exc,
        errlog,
    )

    assert (
        message
        == f'openspec MCP smoke timed out during call_tool openspec after 180s. Inspect {errlog}.'
    )


def test_check_server_ignores_broken_resource_error_after_success(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    runtime_anyio = _require_anyio()
    monkeypatch.setattr(smoke_module, 'apply_pythonpath', lambda env, root, layout=None: env)

    class _FakeStdioClient:
        async def __aenter__(self) -> object:
            return object(), object()

        async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
            raise _FakeExceptionGroup('shutdown', [runtime_anyio.BrokenResourceError()])

    class _FakeSession:
        def __init__(self, _read: object, _write: object) -> None:
            pass

        async def __aenter__(self) -> object:
            return self

        async def __aexit__(self, exc_type: object, exc: object, tb: object) -> object:
            return False

        async def initialize(self) -> object:
            return {'ok': True}

        async def list_tools(self) -> object:
            return TestNamespace(tools=[TestNamespace(name='get_config')])

    runtime = _runtime(
        client_session=_FakeSession,
        stdio_server_parameters=lambda **kwargs: kwargs,
        stdio_client=lambda server, errlog=None: _FakeStdioClient(),
    )

    async def _run() -> object:
        return await smoke_module._check_server(  # noqa: SLF001
            'desktop-commander',
            {'command': 'npx.cmd', 'args': ['-y', '@wonderwhy-er/desktop-commander@0.2.37']},
            str(tmp_path),
            str(tmp_path / 'control_plane'),
            2,
            {},
            layout=TestNamespace(var_dirname='var', tools_state_dirname='tools'),
            runtime=runtime,
        )

    payload = runtime_anyio.run(_run)

    assert payload['name'] == 'desktop-commander'
    assert payload['tool_names'] == ['get_config']
    assert payload['tool_error'] is False


def test_resolve_config_prefers_current_checkout_root_over_config_inference(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    checkout_root = tmp_path / 'checkout'
    checkout_root.mkdir()
    config_root = tmp_path / 'config-root'
    config_root.mkdir()
    monkeypatch.setattr(smoke_module, '_current_checkout_root', lambda: str(checkout_root))
    monkeypatch.setattr(
        smoke_module,
        '_load_config_from_path',
        lambda _path: {
            'mcpServers': {
                'di-effect-ssot': {
                    'command': 'python',
                    'args': ['-m', 'server', '--root', str(config_root)],
                }
            }
        },
    )

    config, resolved_root, resolved_python = smoke_module.resolve_config(
        repo_root_path=None,
        mcp_python=None,
        python_cmd='python',
        ensure_venv_flag=False,
        config_path='ignored.json',
    )

    assert resolved_root == str(checkout_root.resolve())
    assert resolved_python == 'python'
    assert config['mcpServers']['di-effect-ssot']['args'][-1] == str(config_root)


def test_resolve_config_uses_config_inference_when_no_checkout_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    config_root = tmp_path / 'config-root'
    config_root.mkdir()
    monkeypatch.setattr(smoke_module, '_current_checkout_root', lambda: None)
    monkeypatch.setattr(
        smoke_module,
        '_load_config_from_path',
        lambda _path: {
            'mcpServers': {
                'di-effect-ssot': {
                    'command': 'python',
                    'args': ['-m', 'server', '--root', str(config_root)],
                }
            }
        },
    )

    _config, resolved_root, resolved_python = smoke_module.resolve_config(
        repo_root_path=None,
        mcp_python=None,
        python_cmd='python',
        ensure_venv_flag=False,
        config_path='ignored.json',
    )

    assert resolved_root == str(config_root.resolve())
    assert resolved_python == 'python'


def test_resolve_config_infers_repo_local_python_from_config(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    venv_python = tmp_path / 'var' / 'venvs' / 'mcp' / 'bin' / 'python'
    monkeypatch.setattr(smoke_module, '_current_checkout_root', lambda: str(tmp_path))
    monkeypatch.setattr(
        smoke_module,
        '_load_config_from_path',
        lambda _path: {
            'mcpServers': {
                'context7': {'command': 'npx', 'args': ['-y', '@upstash/context7-mcp']},
                'openspec': {
                    'command': 'var/venvs/mcp/bin/python',
                    'args': ['-m', 'di_effect_tooling.mcp.servers.spec_native'],
                },
            }
        },
    )

    _config, _resolved_root, resolved_python = smoke_module.resolve_config(
        repo_root_path=None,
        mcp_python=None,
        python_cmd='python',
        ensure_venv_flag=False,
        config_path='ignored.json',
    )

    assert resolved_python == str(venv_python.resolve())


def test_run_smoke_rejects_unknown_requested_servers(tmp_path: Path) -> None:
    runtime_anyio = _require_anyio()
    with pytest.raises(SystemExit, match='Requested MCP servers not configured: gitlab'):
        runtime_anyio.run(
            smoke_module._run_smoke,  # noqa: SLF001
            {'mcpServers': {'di-effect-ssot': {'command': 'python', 'args': ['-m', 'server']}}},
            str(tmp_path),
            1,
            ['gitlab'],
            TestNamespace(var_dirname='var', tools_state_dirname='tools'),
            None,
            _runtime(),
        )


def test_run_smoke_sync_returns_runtime_results(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}

    class _FakeAnyio:
        def run(self, func: object, *args: object) -> object:
            calls['func'] = func
            calls['args'] = args
            return [{'name': 'di-effect-ssot', 'ok': True, 'tool_error': False}]

    monkeypatch.setattr(smoke_module, '_require_mcp', lambda: _runtime(anyio=_FakeAnyio()))

    results = smoke_module.run_smoke_sync(
        {'mcpServers': {'di-effect-ssot': {'command': 'python', 'args': ['-m', 'server']}}},
        str(tmp_path),
        4,
        ['di-effect-ssot'],
    )

    assert results == [{'name': 'di-effect-ssot', 'ok': True, 'tool_error': False}]
    assert calls['func'] == smoke_module._run_smoke  # noqa: SLF001
    assert calls['args'][2] == 4


def test_ensure_control_plane_layout_runs_control_plane_cli_sync(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    control_plane_dir = tmp_path / 'control-plane'
    call = {}

    def _fake_run_command(command: object, *, cwd: object, env: object, check: object) -> None:
        call['command'] = command
        call['cwd'] = cwd
        call['env'] = env
        call['check'] = check
        target = Path(env['CONTROL_PLANE_RUNTIME_DIR'])
        (target / 'handoffs').mkdir(parents=True, exist_ok=True)
        (target / 'leases').mkdir(parents=True, exist_ok=True)
        (target / 'board.md').write_text('# board\n', encoding='utf-8')

    monkeypatch.setattr(smoke_module, 'run_command', _fake_run_command)

    smoke_module._ensure_control_plane_layout(  # noqa: SLF001
        str(smoke_module.repo_root()),
        sys.executable,
        None,
        str(control_plane_dir),
    )

    assert call['command'] == smoke_module.build_control_plane_cli_command(
        'sync',
        python_executable=sys.executable,
    )
    assert call['cwd'] == smoke_module.repo_root()
    assert call['env']['CONTROL_PLANE_RUNTIME_DIR'] == str(control_plane_dir)
    assert call['check'] is True
    assert (control_plane_dir / 'board.md').is_file()
    assert (control_plane_dir / 'handoffs').is_dir()
    assert (control_plane_dir / 'leases').is_dir()


def test_ensure_control_plane_layout_reuses_existing_runtime(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    control_plane_dir = tmp_path / 'control-plane'
    control_plane_dir.mkdir()
    (control_plane_dir / 'board.md').write_text('# board\n', encoding='utf-8')

    def _fail_run_command(*_args: object, **_kwargs: object) -> NoReturn:
        raise AssertionError('existing control-plane runtime must not be reinitialized')

    monkeypatch.setattr(smoke_module, 'run_command', _fail_run_command)

    smoke_module._ensure_control_plane_layout(  # noqa: SLF001
        str(smoke_module.repo_root()),
        sys.executable,
        None,
        str(control_plane_dir),
    )


def test_smoke_failure_hint_reports_protected_resource_mismatch(tmp_path: Path) -> None:
    errlog = tmp_path / 'mcp_smoke_gitlab.log'
    errlog.write_text(
        (
            'Connection error: Error: Protected resource http://localhost:8081/mcp '
            'does not match expected http://localhost:8080/mcp (or origin)\n'
        ),
        encoding='utf-8',
    )

    message = smoke_diagnostics_module._smoke_failure_hint_from_errlog(  # noqa: SLF001
        name='gitlab',
        errlog_path=errlog,
    )

    assert 'http://localhost:8081/mcp' in message
    assert 'http://localhost:8080/mcp' in message
    assert 'gitlab MCP auth resolved protected resource' in message


def test_smoke_failure_hint_reports_connection_refused(tmp_path: Path) -> None:
    errlog = tmp_path / 'mcp_smoke_gitlab.log'
    errlog.write_text(
        (
            '[39080] Connecting to remote server: http://localhost:8080/mcp\n'
            "    code: 'ECONNREFUSED'\n"
        ),
        encoding='utf-8',
    )

    message = smoke_diagnostics_module._smoke_failure_hint_from_errlog(  # noqa: SLF001
        name='gitlab',
        errlog_path=errlog,
    )

    assert 'http://localhost:8080/mcp' in message
    assert 'gitlab MCP endpoint http://localhost:8080/mcp refused the connection' in message


def test_smoke_failure_hint_reports_auth_server_connection_refused(tmp_path: Path) -> None:
    errlog = tmp_path / 'mcp_smoke_gitlab.log'
    errlog.write_text(
        (
            '[48832] Discovered authorization server: http://127.0.0.1:8080/hub\n'
            '[48832] Connecting to remote server: http://localhost:8080/mcp\n'
            "    code: 'ECONNREFUSED'\n"
            "    address: '127.0.0.1'\n"
            '    port: 8080\n'
        ),
        encoding='utf-8',
    )

    message = smoke_diagnostics_module._smoke_failure_hint_from_errlog(  # noqa: SLF001
        name='gitlab',
        errlog_path=errlog,
    )

    assert 'http://127.0.0.1:8080/hub' in message
    assert 'http://localhost:8080/mcp' in message
    assert 'gitlab MCP auth server http://127.0.0.1:8080/hub refused the connection' in message


def test_smoke_failure_hint_reports_non_local_http_requires_allow_http(tmp_path: Path) -> None:
    errlog = tmp_path / 'mcp_smoke_gitlab.log'
    errlog.write_text(
        (
            '[830] Error: Non-HTTPS URLs are only allowed for localhost or when --allow-http '
            'flag is provided\n'
        ),
        encoding='utf-8',
    )

    message = smoke_diagnostics_module._smoke_failure_hint_from_errlog(  # noqa: SLF001
        name='gitlab',
        errlog_path=errlog,
    )

    assert '--allow-http' in message
    assert 'https:// or localhost' in message
    assert 'gitlab MCP rejected a plain HTTP endpoint' in message
