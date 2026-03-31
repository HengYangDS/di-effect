"""Tests for di_effect_tooling.mcp.runtime.smoke."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.mcp.runtime.smoke as smoke_module
from di_effect_tooling.mcp.runtime.smoke import _expand_env_value
from di_effect_tooling.mcp.runtime.smoke import _is_ignorable_stdio_shutdown_error
from di_effect_tooling.mcp.runtime.smoke import _normalize_argv
from di_effect_tooling.mcp.runtime.smoke import _normalize_env
from di_effect_tooling.mcp.runtime.smoke import _resolve_check_server_timeout
from di_effect_tooling.mcp.runtime.smoke import _resolve_tool_call_timeout
from di_effect_tooling.mcp.runtime.smoke import _resolve_tool_calls
from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec

if sys.version_info < (3, 9):
    pytest.skip(
        'MCP smoke tests require Python 3.9+ runtime dependencies.',
        allow_module_level=True,
    )

anyio = importlib.import_module('anyio')


class _FakeExceptionGroup(Exception):
    def __init__(self, message: str, exceptions) -> None:
        super().__init__(message)
        self.exceptions = tuple(exceptions)


# ============================================================================
# Tests
# ============================================================================


def test_expand_env_value_supports_multiple_placeholder_styles(monkeypatch):
    monkeypatch.setenv('MCP_TOKEN', 'abc123')
    rendered = _expand_env_value('${MCP_TOKEN}|$MCP_TOKEN|%MCP_TOKEN%|${MISSING}')
    assert rendered == 'abc123|abc123|abc123|${MISSING}'


def test_normalize_env_expands_placeholders(monkeypatch):
    monkeypatch.setenv('MCP_TOKEN', 'secret')
    env = _normalize_env({'TOKEN': '${MCP_TOKEN}', 'EMPTY': None})
    assert env == {'TOKEN': 'secret'}


def test_normalize_argv_expands_placeholders(monkeypatch):
    monkeypatch.setenv('MCP_URL', 'http://localhost:8081/mcp')
    argv = _normalize_argv(['mcp-remote', '${MCP_URL}', '--header', 'X:${MISSING}'])
    assert argv == ['mcp-remote', 'http://localhost:8081/mcp', '--header', 'X:${MISSING}']


def test_resolve_tool_calls_applies_runtime_override():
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
    assert calls['di-effect-runbook'][0] == 'runbook_get'


def test_resolve_tool_call_timeout_respects_probe_timeout_with_grace():
    assert _resolve_tool_call_timeout(20, None) == 20
    assert _resolve_tool_call_timeout(20, {'timeout_seconds': 10}) == 20
    assert _resolve_tool_call_timeout(20, {'timeout_seconds': 30}) == 35


def test_resolve_check_server_timeout_budget_extends_for_probe_timeout():
    assert _resolve_check_server_timeout(20, None) == 40
    assert _resolve_check_server_timeout(20, ('openspec', {'timeout_seconds': 30})) == 55


def test_is_ignorable_stdio_shutdown_error_accepts_broken_resource_group(monkeypatch):
    monkeypatch.setattr(smoke_module, 'anyio', anyio)
    exc = _FakeExceptionGroup('shutdown', [anyio.BrokenResourceError()])
    assert _is_ignorable_stdio_shutdown_error(exc) is True


def test_is_ignorable_stdio_shutdown_error_rejects_non_broken_resource(monkeypatch):
    monkeypatch.setattr(smoke_module, 'anyio', anyio)
    exc = _FakeExceptionGroup('shutdown', [RuntimeError('boom')])
    assert _is_ignorable_stdio_shutdown_error(exc) is False


def test_check_server_ignores_broken_resource_error_after_success(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(smoke_module, 'anyio', anyio)
    monkeypatch.setattr(smoke_module, 'StdioServerParameters', lambda **kwargs: kwargs)
    monkeypatch.setattr(smoke_module, 'apply_pythonpath', lambda env, root, layout=None: env)

    class _FakeStdioClient(object):
        async def __aenter__(self):
            return object(), object()

        async def __aexit__(self, exc_type, exc, tb):
            raise _FakeExceptionGroup('shutdown', [anyio.BrokenResourceError()])

    class _FakeSession(object):
        def __init__(self, _read, _write) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def initialize(self):
            return {'ok': True}

        async def list_tools(self):
            return SimpleNamespace(tools=[SimpleNamespace(name='get_config')])

    monkeypatch.setattr(
        smoke_module,
        'stdio_client',
        lambda server, errlog=None: _FakeStdioClient(),
    )
    monkeypatch.setattr(smoke_module, 'ClientSession', _FakeSession)

    async def _run():
        return await smoke_module._check_server(  # noqa: SLF001
            'desktop-commander',
            {'command': 'npx.cmd', 'args': ['-y', '@wonderwhy-er/desktop-commander@0.2.37']},
            str(tmp_path),
            str(tmp_path / 'agents'),
            2,
            {},
            layout=SimpleNamespace(var_dirname='var', tools_state_dirname='tools'),
        )

    payload = anyio.run(_run)

    assert payload['name'] == 'desktop-commander'
    assert payload['tool_names'] == ['get_config']
    assert payload['tool_error'] is False


def test_check_server_extends_call_timeout_from_probe_args(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(smoke_module, 'anyio', anyio)
    monkeypatch.setattr(smoke_module, 'StdioServerParameters', lambda **kwargs: kwargs)
    monkeypatch.setattr(smoke_module, 'apply_pythonpath', lambda env, root, layout=None: env)

    recorded_timeouts = []

    class _FakeFailAfter(object):
        def __init__(self, seconds: int) -> None:
            self.seconds = seconds

        def __enter__(self):
            recorded_timeouts.append(self.seconds)
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    def _fake_fail_after(seconds: int):
        return _FakeFailAfter(seconds)

    monkeypatch.setattr(smoke_module.anyio, 'fail_after', _fake_fail_after)

    class _FakeResult(object):
        def __init__(self) -> None:
            self.isError = False

        def model_dump(self):
            return {'ok': True}

    class _FakeStdioClient(object):
        async def __aenter__(self):
            return object(), object()

        async def __aexit__(self, exc_type, exc, tb):
            return False

    class _FakeSession(object):
        def __init__(self, _read, _write) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def initialize(self):
            return {'ok': True}

        async def list_tools(self):
            return SimpleNamespace(tools=[SimpleNamespace(name='openspec')])

        async def call_tool(self, _tool_name, _tool_args):
            return _FakeResult()

    monkeypatch.setattr(
        smoke_module,
        'stdio_client',
        lambda server, errlog=None: _FakeStdioClient(),
    )
    monkeypatch.setattr(smoke_module, 'ClientSession', _FakeSession)

    async def _run():
        return await smoke_module._check_server(  # noqa: SLF001
            'openspec',
            {'command': 'python', 'args': ['-m', 'server']},
            str(tmp_path),
            str(tmp_path / 'agents'),
            20,
            {'openspec': ('openspec', {'args': ['list', '--json'], 'timeout_seconds': 30})},
            layout=SimpleNamespace(var_dirname='var', tools_state_dirname='tools'),
        )

    payload = anyio.run(_run)

    assert payload['name'] == 'openspec'
    assert payload['tool_names'] == ['openspec']
    assert payload['tool_error'] is False
    assert recorded_timeouts == [20, 20, 35]


def test_resolve_config_prefers_current_checkout_root_over_config_inference(
    monkeypatch, tmp_path: Path
):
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


def test_resolve_config_uses_config_inference_when_no_checkout_root(monkeypatch, tmp_path: Path):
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


def test_run_smoke_rejects_unknown_requested_servers(tmp_path: Path):
    with pytest.raises(SystemExit, match='Requested MCP servers not configured: youtrack'):
        anyio.run(
            smoke_module._run_smoke,  # noqa: SLF001
            {'mcpServers': {'di-effect-ssot': {'command': 'python', 'args': ['-m', 'server']}}},
            str(tmp_path),
            1,
            ['youtrack'],
            SimpleNamespace(var_dirname='var', tools_state_dirname='tools'),
            None,
        )


def test_run_smoke_converts_system_exit_into_structured_server_failure(monkeypatch, tmp_path: Path):
    async def _raise_system_exit(*_args, **_kwargs):
        raise SystemExit('MCP server config missing or invalid: args')

    monkeypatch.setattr(smoke_module, 'anyio', anyio)
    monkeypatch.setattr(smoke_module, '_check_server', _raise_system_exit)

    results = anyio.run(
        smoke_module._run_smoke,  # noqa: SLF001
        {'mcpServers': {'openspec': {'command': 'python', 'args': ['-m', 'server']}}},
        str(tmp_path),
        1,
        ['openspec'],
        SimpleNamespace(var_dirname='var', tools_state_dirname='tools'),
        None,
    )

    assert results == [
        {
            'name': 'openspec',
            'ok': False,
            'error': 'MCP server config missing or invalid: args',
        }
    ]


def test_smoke_failure_hint_reports_youtrack_protected_resource_mismatch(tmp_path: Path):
    errlog = tmp_path / 'mcp_smoke_youtrack.log'
    errlog.write_text(
        (
            'Connection error: Error: Protected resource http://localhost:8080/mcp '
            'does not match expected http://localhost:8081/mcp (or origin)\n'
        ),
        encoding='utf-8',
    )

    message = smoke_module._smoke_failure_hint_from_errlog(  # noqa: SLF001
        name='youtrack',
        errlog_path=errlog,
    )

    assert 'http://localhost:8080/mcp' in message
    assert 'http://localhost:8081/mcp' in message
    assert 'var/tools/youtrack/{conf,data}' in message


def test_smoke_failure_hint_reports_youtrack_connection_refused(tmp_path: Path):
    errlog = tmp_path / 'mcp_smoke_youtrack.log'
    errlog.write_text(
        (
            '[39080] Connecting to remote server: http://localhost:8081/mcp\n'
            "    code: 'ECONNREFUSED'\n"
        ),
        encoding='utf-8',
    )

    message = smoke_module._smoke_failure_hint_from_errlog(  # noqa: SLF001
        name='youtrack',
        errlog_path=errlog,
    )

    assert 'http://localhost:8081/mcp' in message
    assert 'repo-local work-tracking runtime is not reachable' in message


def test_smoke_failure_hint_reports_youtrack_auth_server_connection_refused(tmp_path: Path):
    errlog = tmp_path / 'mcp_smoke_youtrack.log'
    errlog.write_text(
        (
            '[48832] Discovered authorization server: http://127.0.0.1:8080/hub\n'
            '[48832] Connecting to remote server: http://localhost:8081/mcp\n'
            "    code: 'ECONNREFUSED'\n"
            "    address: '127.0.0.1'\n"
            '    port: 8080\n'
        ),
        encoding='utf-8',
    )

    message = smoke_module._smoke_failure_hint_from_errlog(  # noqa: SLF001
        name='youtrack',
        errlog_path=errlog,
    )

    assert 'http://127.0.0.1:8080/hub' in message
    assert 'http://localhost:8081/mcp' in message
    assert 'Hub auth URL' in message


def test_smoke_failure_hint_reports_youtrack_non_local_http_requires_allow_http(tmp_path: Path):
    errlog = tmp_path / 'mcp_smoke_youtrack.log'
    errlog.write_text(
        (
            '[830] Error: Non-HTTPS URLs are only allowed for localhost or when --allow-http '
            'flag is provided\n'
        ),
        encoding='utf-8',
    )

    message = smoke_module._smoke_failure_hint_from_errlog(  # noqa: SLF001
        name='youtrack',
        errlog_path=errlog,
    )

    assert '--allow-http' in message
    assert 'host.docker.internal' in message
    assert 'YOUTRACK_MCP_URL' in message
