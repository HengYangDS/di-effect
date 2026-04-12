"""Human-facing MCP CLI reporting regressions."""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.mcp.cli as cli_module
from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec
from tests._json import write_json_document_file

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


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _expected_npx_command() -> str:
    return 'npx.cmd' if os.name == 'nt' else 'npx'


def _patch_assembly_loader(monkeypatch) -> None:
    assembly = cli_module.load_mcp_assembly(root=_repo_root())
    monkeypatch.setattr(cli_module, '_load_mcp_assembly_or_exit', lambda **_kwargs: assembly)


def _valid_mcp_config() -> dict:
    return {
        'mcpServers': {
            'di-effect-ssot': {'command': 'python'},
            'desktop-commander': {
                'command': _expected_npx_command(),
                'args': ['-y', '@wonderwhy-er/desktop-commander@0.2.37'],
            },
        }
    }


def _write_mcp_config(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(path, payload, indent=None)


def _capture_report(emitted: list):
    def _emit(message, **kwargs):
        emitted.append((message, kwargs))

    return _emit


# ============================================================================
# Tests
# ============================================================================


def test_doctor_human_output_uses_report_sections(monkeypatch, tmp_path):
    config_path = tmp_path / '.junie' / 'mcp' / 'mcp.json'
    emitted = []
    _write_mcp_config(config_path, _valid_mcp_config())
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(
        cli_module,
        'run_command',
        lambda *_args, **_kwargs: subprocess.CompletedProcess(['python'], 0, 'Python 3.12', ''),
    )
    monkeypatch.setattr(cli_module, 'find_executable', lambda name: f'/bin/{name}')
    monkeypatch.setattr(cli_module, 'load_template_text', lambda: '{"mcpServers":{}}')
    monkeypatch.setattr(cli_module, '_resolve_shared_overlay', lambda *_args, **_kwargs: {})
    monkeypatch.setattr(
        cli_module,
        'resolve_clients',
        lambda *_args, **_kwargs: [{'key': 'junie', 'config_path': str(config_path)}],
    )
    monkeypatch.setattr(cli_module, 'emit_report', _capture_report(emitted))

    assert cli_module.doctor(None, repo_root_path=str(tmp_path), json_output=False) == 0

    report, kwargs = emitted[-1]
    assert report.startswith('MCP Doctor\n==========')
    assert 'Summary' in report
    assert 'Launchers' in report
    assert 'Checks' in report
    assert 'Required failures : 0' in report
    assert kwargs['report_type'] == 'mcp_doctor'
    assert kwargs['report_title'] == 'MCP Doctor'
    assert [section['title'] for section in kwargs['report_sections']] == [
        'Summary',
        'Launchers',
        'Checks',
    ]


def test_gate_human_output_uses_report_sections(monkeypatch, tmp_path):
    event_path = tmp_path / 'events.jsonl'
    emitted = []
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(
        cli_module,
        'load_template_text',
        lambda: (
            '{'
            '"mcpServers":{'
            '"di-effect-ssot":{"command":"python"},'
            '"di-effect-runbook":{"command":"python"}'
            '}'
            '}'
        ),
    )
    monkeypatch.setattr(
        cli_module,
        '_resolve_shared_overlay',
        lambda *_args, **_kwargs: {
            'mcpServers': {
                'context7': {'command': 'npx'},
                'docs-mcp-server': {
                    'command': 'npx',
                    'args': ['-y', '@arabold/docs-mcp-server@2.0.4'],
                },
                'memory': {'command': 'npx'},
                'local-skills': {'command': 'npx'},
                'skills-search': {'command': 'npx', 'args': ['-y', 'skills-search-mcp@0.2.0']},
            }
        },
    )
    monkeypatch.setattr(cli_module, 'emit_report', _capture_report(emitted))

    assert (
        cli_module.gate(
            None,
            profile='agentic-memory',
            stage='plan',
            require_servers=None,
            strict=True,
            event_log_path=str(event_path),
            json_output=False,
        )
        == 0
    )

    report, kwargs = emitted[-1]
    assert report.startswith('MCP Gate\n========')
    assert 'Required Servers' in report
    assert 'Available Servers' in report
    assert 'Event log' in report
    assert kwargs['report_type'] == 'mcp_gate'
    assert kwargs['report_title'] == 'MCP Gate'
    assert [section['title'] for section in kwargs['report_sections']] == [
        'Summary',
        'Required Servers',
        'Available Servers',
    ]


def test_explain_profile_human_output_uses_report_sections(monkeypatch):
    emitted = []
    monkeypatch.setattr(cli_module, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(cli_module, 'emit_report', _capture_report(emitted))

    assert (
        cli_module.explain_profile(
            None,
            repo_root_path=str(_repo_root()),
            profile='default',
            json_output=False,
        )
        == 0
    )

    report, kwargs = emitted[-1]
    assert report.startswith('MCP Profile\n')
    assert 'Providers' in report
    assert 'Components' in report
    assert 'Environment' in report
    assert 'Gate Requirements' in report
    assert kwargs['report_type'] == 'mcp_profile'
    assert kwargs['report_title'] == 'MCP Profile'
    assert [section['title'] for section in kwargs['report_sections']] == [
        'Summary',
        'Providers',
        'Components',
        'Environment',
        'Gate Requirements',
    ]


def test_validate_assembly_human_output_uses_report_sections(monkeypatch):
    emitted = []
    monkeypatch.setattr(cli_module, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(cli_module, 'emit_report', _capture_report(emitted))

    assert (
        cli_module.validate_assembly(
            None,
            repo_root_path=str(_repo_root()),
            profile='default',
            json_output=False,
            check_env=False,
        )
        == 0
    )

    report, kwargs = emitted[-1]
    assert report.startswith('MCP Assembly\n')
    assert 'Summary' in report
    assert 'Assembly' in report
    assert 'Selected profiles' in report
    assert kwargs['report_type'] == 'mcp_assembly'
    assert kwargs['report_title'] == 'MCP Assembly'
    assert [section['title'] for section in kwargs['report_sections']] == [
        'Summary',
        'Assembly',
        'Aliases',
    ]
