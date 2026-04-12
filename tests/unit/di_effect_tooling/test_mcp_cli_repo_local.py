"""Repo-local MCP CLI regression tests."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.mcp.cli as cli_module
from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec

# ============================================================================
# Helpers
# ============================================================================


def _passthrough_prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


def _runtime_spec() -> McpRuntimeSpec:
    return McpRuntimeSpec(
        mcp_version='mcp>=1.0.0',
        repo_packages=(),
        runtime_import_checks=(),
        runtime_attr_checks=(),
        default_server_names=('di-effect-ssot',),
        default_timeout=20,
        doctor_optional_executables=('docker',),
        host_command_policy=McpRuntimeSpec.from_mapping(
            {
                'mcp_version': 'mcp>=1.0.0',
                'repo_packages': [],
                'runtime_import_checks': [],
                'runtime_attr_checks': [],
                'default_server_names': ['di-effect-ssot'],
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
        smoke_tool_calls=(),
    )


def _capture_report(emitted: list):
    def _emit(message, **kwargs):
        emitted.append((message, kwargs))

    return _emit


# ============================================================================
# Tests
# ============================================================================


def test_smoke_uses_repo_local_ai_config_when_requested(monkeypatch, tmp_path):
    captured = {}
    monkeypatch.setattr(cli_module, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())

    def _fake_resolve_config(**kwargs):
        captured['config_path'] = kwargs['config_path']
        return ({'mcpServers': {}}, str(tmp_path), 'python')

    monkeypatch.setattr(cli_module, 'resolve_config', _fake_resolve_config)
    monkeypatch.setattr(cli_module, '_mcp_available', lambda: True)
    monkeypatch.setattr(cli_module, 'run_smoke_sync', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(cli_module, 'emit_line', lambda *_args, **_kwargs: None)

    assert (
        cli_module.smoke(
            None,
            repo_root_path=str(tmp_path),
            mcp_python=None,
            python_cmd='python',
            ensure_venv_flag=False,
            timeout=5,
            servers=None,
            mcp_config=None,
            use_ai_config=False,
            use_junie_config=False,
            use_repo_local_ai_config=True,
            write_event=False,
        )
        == 0
    )

    assert captured['config_path'] == str((tmp_path / '.ai' / 'mcp' / 'mcp.json').resolve())


def test_run_smoke_subprocess_passes_repo_local_ai_flag(monkeypatch, tmp_path):
    captured = {}
    monkeypatch.setattr(cli_module, 'build_pythonpath', lambda root: 'PYTHONPATH-BASE')

    def _fake_run_command(command, cwd, env):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env)
        return subprocess.CompletedProcess(command, 0, '', '')

    monkeypatch.setattr(cli_module, 'run_command', _fake_run_command)

    args = SimpleNamespace(
        repo_root_path=str(tmp_path),
        timeout=5,
        servers='youtrack',
        mcp_config=None,
        use_ai_config=False,
        use_junie_config=False,
        use_repo_local_ai_config=True,
        write_event=False,
        event_log_path=None,
    )

    assert cli_module._run_smoke_subprocess(args, 'python', str(tmp_path)) == 0  # noqa: SLF001
    assert '--use-repo-local-ai-config' in captured['command']
    assert captured['cwd'] == Path(tmp_path)
    assert captured['env']['PYTHONPATH'] == 'PYTHONPATH-BASE'


def test_paths_human_output_uses_report(monkeypatch, tmp_path):
    emitted = []
    monkeypatch.setattr(cli_module, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(
        cli_module, 'resolve_pycharm_root', lambda *_args: str(tmp_path / 'pycharm')
    )
    monkeypatch.setattr(
        cli_module,
        'emit_report',
        _capture_report(emitted),
    )

    assert cli_module.paths(None, repo_root_path=str(tmp_path), pycharm_config_root=None) == 0

    report, kwargs = emitted[-1]
    assert report.startswith('MCP Paths\n')
    assert 'Repo root' in report
    assert 'PyCharm root' in report
    assert 'Junie config' in report
    assert 'AI config' in report
    assert 'Repo-local AI config' in report
    assert kwargs['report_type'] == 'mcp_paths'
    assert kwargs['report_title'] == 'MCP Paths'
    assert [section['title'] for section in kwargs['report_sections']] == ['Summary']


def test_list_clients_human_output_uses_report(monkeypatch, tmp_path):
    emitted = []
    monkeypatch.setattr(cli_module, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(
        cli_module,
        'resolve_clients',
        lambda *_args: [
            {'label': 'Junie', 'config_path': str(tmp_path / 'junie.json')},
            {'label': 'AI Assistant', 'config_path': str(tmp_path / 'ai.json')},
        ],
    )
    monkeypatch.setattr(
        cli_module,
        'emit_report',
        _capture_report(emitted),
    )

    assert cli_module.list_clients(None) == 0

    report, kwargs = emitted[-1]
    assert report.startswith('MCP Clients\n')
    assert 'Clients' in report
    assert 'Junie' in report
    assert 'AI Assistant' in report
    assert 'Repo-local AI' in report
    assert kwargs['report_type'] == 'mcp_clients'
    assert kwargs['report_title'] == 'MCP Clients'
    assert [section['title'] for section in kwargs['report_sections']] == ['Clients']
