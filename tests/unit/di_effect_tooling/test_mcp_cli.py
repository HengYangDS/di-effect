"""Tests for di_effect_tooling.mcp.cli."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import subprocess
from pathlib import Path

import pytest

import di_effect_tooling.mcp.cli as cli_module
from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec

# ============================================================================
# Helpers
# ============================================================================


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


def _doctor_check_name(executable: str) -> str:
    token = ''.join(ch.lower() if ch.isalnum() else '_' for ch in executable).strip('_')
    return 'exe_{0}'.format(token or 'command')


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
    path.write_text(json.dumps(payload), encoding='utf-8')


def _capture_report(emitted: list):
    def _emit(message, **kwargs):
        emitted.append((message, kwargs))

    return _emit


# ============================================================================
# Tests
# ============================================================================


def test_resolve_shared_overlay_raises_for_missing_shared_config(tmp_path):
    root = _repo_root()
    missing = tmp_path / 'missing.json'
    with pytest.raises(SystemExit, match='Shared MCP config not found'):
        cli_module._resolve_shared_overlay(
            str(root),
            'python',
            shared_config=str(missing),
            skip_shared=False,
            profile='default',
        )


def test_resolve_shared_overlay_raises_for_unknown_profile():
    root = _repo_root()
    with pytest.raises(SystemExit, match='Unknown MCP profile'):
        cli_module._resolve_shared_overlay(
            str(root),
            'python',
            shared_config=None,
            skip_shared=False,
            profile='unknown',
        )


def test_resolve_shared_overlay_agentic_team_gitlab_contains_gitlab_server():
    root = _repo_root()
    payload = cli_module._resolve_shared_overlay(
        str(root),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='agentic-team-gitlab',
    )
    assert 'gitlab' in payload['mcpServers']


def test_resolve_shared_overlay_default_profile_includes_memory_base():
    root = _repo_root()
    payload = cli_module._resolve_shared_overlay(
        str(root),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='default',
    )
    servers = payload['mcpServers']
    assert 'filesystem' in servers
    assert 'memory' in servers


def test_resolve_shared_overlay_default_profile_uses_official_everything_server():
    root = _repo_root()
    payload = cli_module._resolve_shared_overlay(
        str(root),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='default',
    )
    args = payload['mcpServers']['everything']['args']
    assert any('@modelcontextprotocol/server-everything@2026.1.26' in item for item in args)
    assert all('mcp-server-everything@0.0.1-security' not in item for item in args)


def test_build_target_drift_detail_reports_windows_wrapper_addition():
    detail = cli_module._build_target_drift_detail(  # noqa: SLF001
        Path('var/test-fixtures/junie/mcp/mcp.json'),
        {'mcpServers': {'filesystem': {'command': 'npx'}}},
        {'mcpServers': {'filesystem': {'command': 'npx.cmd'}}},
        runtime_spec=_runtime_spec(),
    )

    assert 'rewrite managed launchers to Windows .cmd wrappers' in detail


def test_build_target_drift_detail_reports_windows_wrapper_removal():
    detail = cli_module._build_target_drift_detail(  # noqa: SLF001
        Path('var/test-fixtures/junie/mcp/mcp.json'),
        {'mcpServers': {'filesystem': {'command': 'npx.cmd'}}},
        {'mcpServers': {'filesystem': {'command': 'npx'}}},
        runtime_spec=_runtime_spec(),
    )

    assert 'remove Windows launcher wrappers for the current host' in detail


def test_build_target_drift_detail_reports_missing_desktop_commander():
    detail = cli_module._build_target_drift_detail(  # noqa: SLF001
        Path('var/test-fixtures/junie/mcp/mcp.json'),
        {'mcpServers': {'di-effect-ssot': {'command': 'python'}}},
        {'mcpServers': {'di-effect-ssot': {'command': 'python'}}},
        runtime_spec=_runtime_spec(),
        missing_required_servers=('desktop-commander',),
    )

    assert 'add desktop-commander' in detail


def test_resolve_shared_overlay_docs_memory_profile_merges_over_default():
    root = _repo_root()
    payload = cli_module._resolve_shared_overlay(
        str(root),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='docs-memory',
    )
    servers = payload['mcpServers']
    assert 'filesystem' in servers
    assert 'context7' in servers
    assert 'memory' in servers
    assert any('mcp-ai-memory' in item for item in servers['memory']['args'])
    memory_env = payload['mcpServers']['memory']['env']
    assert memory_env['MEMORY_DB_URL'] == memory_env['DATABASE_URL']


def test_resolve_shared_overlay_agentic_memory_profile_adds_skills():
    root = _repo_root()
    payload = cli_module._resolve_shared_overlay(
        str(root),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='agentic-memory',
    )
    servers = payload['mcpServers']
    assert 'filesystem' in servers
    assert 'context7' in servers
    assert 'memory-local' in servers
    assert 'local-skills' in servers


def test_resolve_shared_overlay_agentic_team_profile_adds_youtrack():
    root = _repo_root()
    payload = cli_module._resolve_shared_overlay(
        str(root),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='agentic-team',
    )
    servers = payload['mcpServers']
    assert 'filesystem' in servers
    assert 'context7' in servers
    assert 'memory-local' in servers
    assert 'local-skills' in servers
    assert 'youtrack' in servers


def test_resolve_shared_overlay_agentic_team_gitlab_profile_adds_gitlab():
    root = _repo_root()
    payload = cli_module._resolve_shared_overlay(
        str(root),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='agentic-team-gitlab',
    )
    servers = payload['mcpServers']
    assert 'filesystem' in servers
    assert 'context7' in servers
    assert 'memory-local' in servers
    assert 'local-skills' in servers
    assert 'gitlab' in servers


def test_resolve_shared_overlay_data_platform_profile_merges_over_default():
    root = _repo_root()
    payload = cli_module._resolve_shared_overlay(
        str(root),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='data-platform',
    )
    servers = payload['mcpServers']
    assert 'filesystem' in servers
    assert 'mysql' in servers
    assert 'duckdb' in servers


def test_resolve_shared_overlay_agentic_verify_alias():
    root = _repo_root()
    alias_payload = cli_module._resolve_shared_overlay(
        str(root),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='agentic-verify',
    )
    canonical_payload = cli_module._resolve_shared_overlay(
        str(root),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='data-platform',
    )
    assert set(alias_payload['mcpServers']) == set(canonical_payload['mcpServers'])


def test_install_auto_resolves_all_pycharm_servers_for_non_default_profile(monkeypatch, tmp_path):
    captured = {}

    def _capture_pycharm_servers(value, *_args, **_kwargs):
        captured['pycharm_servers'] = value
        return ['di-effect-ssot']

    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(
        cli_module, 'load_template_text', lambda: '{"mcpServers":{"di-effect-ssot":{}}}'
    )
    monkeypatch.setattr(
        cli_module,
        '_resolve_shared_overlay',
        lambda *_args, **_kwargs: {'mcpServers': {'mysql': {}, 'duckdb': {}}},
    )
    monkeypatch.setattr(
        cli_module,
        'resolve_clients',
        lambda *_args, **_kwargs: [{'key': 'junie', 'config_path': str(tmp_path / 'mcp.json')}],
    )
    monkeypatch.setattr(
        cli_module,
        '_resolve_pycharm_servers',
        _capture_pycharm_servers,
    )
    monkeypatch.setattr(cli_module, 'resolve_pycharm_root', lambda *_args: str(tmp_path))
    monkeypatch.setattr(
        cli_module,
        'update_pycharm_servers',
        lambda *_args, **_kwargs: str(tmp_path / 'options' / 'llm.mcpServers.xml'),
    )
    assert (
        cli_module.install(
            None,
            clients=None,
            skip_ai=False,
            skip_venv=True,
            skip_pycharm=False,
            junie_config=None,
            ai_config=None,
            pycharm_servers=None,
            pycharm_config_root=None,
            shared_config=None,
            profile='agentic-verify',
        )
        == 0
    )
    assert captured['pycharm_servers'] == 'all'


def test_install_fails_when_pycharm_root_cannot_be_resolved(monkeypatch, tmp_path):
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(
        cli_module, 'load_template_text', lambda: '{"mcpServers":{"di-effect-ssot":{}}}'
    )
    monkeypatch.setattr(
        cli_module,
        '_resolve_shared_overlay',
        lambda *_args, **_kwargs: {'mcpServers': {'mysql': {}, 'duckdb': {}}},
    )
    monkeypatch.setattr(
        cli_module,
        'resolve_clients',
        lambda *_args, **_kwargs: [{'key': 'junie', 'config_path': str(tmp_path / 'mcp.json')}],
    )
    monkeypatch.setattr(
        cli_module,
        '_resolve_pycharm_servers',
        lambda *_args, **_kwargs: ['di-effect-ssot'],
    )
    monkeypatch.setattr(
        cli_module,
        'resolve_pycharm_root',
        lambda *_args: (_ for _ in ()).throw(
            ValueError('No installed PyCharm config directory was found under /tmp/jetbrains')
        ),
    )

    with pytest.raises(SystemExit, match='No installed PyCharm config directory was found'):
        cli_module.install(
            None,
            clients=None,
            skip_ai=False,
            skip_venv=True,
            skip_pycharm=False,
            junie_config=None,
            ai_config=None,
            pycharm_servers=None,
            pycharm_config_root=None,
            shared_config=None,
            profile='agentic-verify',
        )


def test_install_sanitizes_local_client_configs_and_preserves_desktop_commander(
    monkeypatch,
    tmp_path,
):
    ai_config = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    ai_config.parent.mkdir(parents=True)
    ai_config.write_text(
        json.dumps(
            {
                'mcpServers': {
                    'desktop-commander': {
                        'command': 'npx',
                        'args': ['-y', '@wonderwhy-er/desktop-commander@0.2.37'],
                    }
                }
            }
        ),
        encoding='utf-8',
    )

    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(
        cli_module,
        'load_template_text',
        lambda: '{"mcpServers":{"di-effect-ssot":{"command":"python"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        '_resolve_shared_overlay',
        lambda *_args, **_kwargs: {
            'mcpServers': {
                'memory': {
                    'command': 'npx',
                    'args': ['-y', 'mcp-ai-memory@2.0.1'],
                    'env': {
                        'DATABASE_URL': 'sqlite:///var/tools/mcp/memory/memory.db',
                        'REDIS_URL': 'redis://127.0.0.1:6379/0',
                    },
                },
                'memory-lite': {
                    'command': 'npx',
                    'args': ['-y', '@modelcontextprotocol/server-memory@2026.1.26'],
                },
                'desktop-commander': {
                    'command': 'npx',
                    'args': ['-y', '@wonderwhy-er/desktop-commander@0.2.37'],
                },
            }
        },
    )
    monkeypatch.setattr(
        cli_module,
        'resolve_clients',
        lambda *_args, **_kwargs: [{'key': 'ai', 'config_path': str(ai_config)}],
    )

    assert (
        cli_module.install(
            None,
            clients='ai',
            skip_ai=False,
            skip_venv=True,
            skip_pycharm=True,
            junie_config=None,
            ai_config=str(ai_config),
            pycharm_servers=None,
            pycharm_config_root=None,
            shared_config=None,
            profile='agentic-memory',
        )
        == 0
    )

    payload = json.loads(ai_config.read_text(encoding='utf-8'))
    servers = payload['mcpServers']
    assert servers['desktop-commander']['command'] == _expected_npx_command()
    assert servers['desktop-commander']['args'] == ['-y', '@wonderwhy-er/desktop-commander@0.2.37']
    assert servers['memory']['args'] == ['-y', '@modelcontextprotocol/server-memory@2026.1.26']
    assert 'env' not in servers['memory']
    assert servers['di-effect-ssot']['command'] == 'python'


def test_install_refreshes_managed_servers_and_preserves_custom_servers(monkeypatch, tmp_path):
    junie_config = tmp_path / '.junie' / 'mcp' / 'mcp.json'
    _write_mcp_config(
        junie_config,
        {
            '_comment': 'stale local Junie config',
            'mcpServers': {
                'filesystem': {
                    'command': 'npx.cmd',
                    'args': ['-y', '@modelcontextprotocol/server-filesystem', '.', '.junie'],
                },
                'everything': {
                    'command': 'npx.cmd',
                    'args': ['-y', 'mcp-server-everything@0.0.1-security'],
                },
                'github': {
                    'command': 'npx.cmd',
                    'args': ['-y', '@modelcontextprotocol/server-github@2024.1.0'],
                    'env': {'GITHUB_PERSONAL_ACCESS_TOKEN': 'hard-coded-token'},
                },
                'youtrack': {
                    'command': 'npx.cmd',
                    'args': ['-y', 'mcp-remote@0.1.0', 'http://localhost:8081/mcp'],
                },
                'jetbrains': {
                    'command': 'java',
                    'args': ['-jar', 'custom-jetbrains.jar'],
                },
            },
        },
    )

    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(
        cli_module,
        'load_template_text',
        lambda: '{"mcpServers":{"di-effect-ssot":{"command":"python"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        '_resolve_shared_overlay',
        lambda *_args, **_kwargs: {
            'mcpServers': {
                'filesystem': {
                    'command': 'npx',
                    'args': ['-y', '@modelcontextprotocol/server-filesystem@2026.1.14', 'C:/repo'],
                },
                'everything': {
                    'command': 'npx',
                    'args': ['-y', '@modelcontextprotocol/server-everything@2026.1.26'],
                },
                'github': {
                    'command': 'npx',
                    'args': ['-y', '@modelcontextprotocol/server-github@2025.4.8'],
                    'env': {
                        'GITHUB_PERSONAL_ACCESS_TOKEN': '${GITHUB_PERSONAL_ACCESS_TOKEN}',
                    },
                },
            }
        },
    )
    monkeypatch.setattr(
        cli_module,
        'resolve_clients',
        lambda *_args, **_kwargs: [{'key': 'junie', 'config_path': str(junie_config)}],
    )

    assert (
        cli_module.install(
            None,
            clients='junie',
            skip_ai=False,
            skip_venv=True,
            skip_pycharm=True,
            junie_config=str(junie_config),
            ai_config=None,
            pycharm_servers=None,
            pycharm_config_root=None,
            shared_config=None,
            profile='default',
        )
        == 0
    )

    payload = json.loads(junie_config.read_text(encoding='utf-8'))
    servers = payload['mcpServers']
    assert '_comment' not in payload
    assert servers['filesystem']['command'] == _expected_npx_command()
    assert servers['filesystem']['args'] == [
        '-y',
        '@modelcontextprotocol/server-filesystem@2026.1.14',
        'C:/repo',
    ]
    assert servers['everything']['args'] == [
        '-y',
        '@modelcontextprotocol/server-everything@2026.1.26',
    ]
    assert servers['github']['env'] == {
        'GITHUB_PERSONAL_ACCESS_TOKEN': '${GITHUB_PERSONAL_ACCESS_TOKEN}'
    }
    assert 'youtrack' not in servers
    assert servers['jetbrains']['args'] == ['-jar', 'custom-jetbrains.jar']
    assert servers['di-effect-ssot']['command'] == 'python'


def test_install_fails_fast_when_shared_config_path_missing(monkeypatch, tmp_path):
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(cli_module, 'load_template_text', lambda: '{"mcpServers":{}}')
    with pytest.raises(SystemExit, match='Shared MCP config not found'):
        cli_module.install(
            None,
            shared_config=str(tmp_path / 'missing.json'),
            skip_shared=False,
            clients=None,
            skip_ai=False,
            skip_venv=True,
            skip_pycharm=True,
            junie_config=None,
            ai_config=None,
            pycharm_servers=None,
            pycharm_config_root=None,
            profile='default',
        )


def test_install_fails_fast_when_base_template_has_unresolved_placeholder(monkeypatch, tmp_path):
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(cli_module, 'load_template_text', lambda: '{"mcpServers":{}}')
    monkeypatch.setattr(
        cli_module,
        'render_template_text',
        lambda *_args, **_kwargs: {
            'mcpServers': {
                'memory-local': {
                    'command': 'npx',
                    'env': {'MEMORY_DB_PATH': '${MEMORY_DB_PATH}'},
                }
            }
        },
    )
    monkeypatch.setattr(cli_module, '_resolve_shared_overlay', lambda *_args, **_kwargs: {})
    with pytest.raises(
        SystemExit,
        match='Unresolved MCP template placeholders detected in base template',
    ):
        cli_module.install(
            None,
            clients=None,
            skip_ai=False,
            skip_venv=True,
            skip_pycharm=True,
            junie_config=None,
            ai_config=None,
            pycharm_servers=None,
            pycharm_config_root=None,
            shared_config=None,
            profile='default',
        )


def test_install_fails_fast_when_shared_overlay_has_unresolved_placeholder(monkeypatch, tmp_path):
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(
        cli_module,
        'load_template_text',
        lambda: '{"mcpServers":{"di-effect-ssot":{"command":"python"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        '_resolve_shared_overlay',
        lambda *_args, **_kwargs: {
            'mcpServers': {
                'memory-local': {
                    'command': 'npx',
                    'env': {'MEMORY_DB_PATH': '${MEMORY_DB_PATH}'},
                }
            }
        },
    )
    with pytest.raises(
        SystemExit,
        match='Unresolved MCP template placeholders detected in shared overlay',
    ):
        cli_module.install(
            None,
            clients=None,
            skip_ai=False,
            skip_venv=True,
            skip_pycharm=True,
            junie_config=None,
            ai_config=None,
            pycharm_servers=None,
            pycharm_config_root=None,
            shared_config=None,
            profile='default',
        )


def test_install_fails_fast_when_shared_overlay_has_repo_unsafe_sqlite_database_url(
    monkeypatch,
    tmp_path,
):
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(
        cli_module,
        'load_template_text',
        lambda: '{"mcpServers":{"di-effect-ssot":{"command":"python"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        '_resolve_shared_overlay',
        lambda *_args, **_kwargs: {
            'mcpServers': {
                'memory': {
                    'command': 'npx',
                    'env': {
                        'DATABASE_URL': 'sqlite:///{0}'.format(tmp_path / 'scratch' / 'memory.db')
                    },
                }
            }
        },
    )
    with pytest.raises(SystemExit, match='Unsafe MCP memory storage config detected'):
        cli_module.install(
            None,
            clients=None,
            skip_ai=False,
            skip_venv=True,
            skip_pycharm=True,
            junie_config=None,
            ai_config=None,
            pycharm_servers=None,
            pycharm_config_root=None,
            shared_config=None,
            profile='default',
        )


def test_render_fails_fast_when_shared_config_path_missing(monkeypatch, tmp_path):
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(cli_module, 'load_template_text', lambda: '{"mcpServers":{}}')
    with pytest.raises(SystemExit, match='Shared MCP config not found'):
        cli_module.render(
            None,
            shared_config=str(tmp_path / 'missing.json'),
            skip_shared=False,
            output_path=None,
            profile='default',
        )


def test_doctor_returns_success_when_checks_pass(monkeypatch, tmp_path):
    config_path = tmp_path / '.junie' / 'mcp' / 'mcp.json'
    _write_mcp_config(config_path, _valid_mcp_config())
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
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
        lambda *_args, **_kwargs: [
            {'key': 'junie', 'config_path': str(config_path)},
        ],
    )
    assert cli_module.doctor(None, repo_root_path=str(tmp_path), json_output=True) == 0


def test_doctor_strict_fails_when_optional_check_is_missing(monkeypatch, tmp_path):
    config_path = tmp_path / '.junie' / 'mcp' / 'mcp.json'
    _write_mcp_config(config_path, _valid_mcp_config())
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(
        cli_module,
        'run_command',
        lambda *_args, **_kwargs: subprocess.CompletedProcess(['python'], 0, 'Python 3.12', ''),
    )
    monkeypatch.setattr(
        cli_module,
        'find_executable',
        lambda name: None if name == 'docker' else f'/bin/{name}',
    )
    monkeypatch.setattr(cli_module, 'load_template_text', lambda: '{"mcpServers":{}}')
    monkeypatch.setattr(cli_module, '_resolve_shared_overlay', lambda *_args, **_kwargs: {})
    monkeypatch.setattr(
        cli_module,
        'resolve_clients',
        lambda *_args, **_kwargs: [
            {'key': 'junie', 'config_path': str(config_path)},
        ],
    )
    assert cli_module.doctor(None, repo_root_path=str(tmp_path), json_output=True, strict=True) == 1


def test_doctor_derives_required_launchers_from_managed_payload(monkeypatch, tmp_path):
    config_path = tmp_path / '.junie' / 'mcp' / 'mcp.json'
    emitted = []
    _write_mcp_config(config_path, _valid_mcp_config())
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(
        cli_module,
        'run_command',
        lambda *_args, **_kwargs: subprocess.CompletedProcess(['python'], 0, 'Python 3.12', ''),
    )

    def _find_executable(name: str):
        return {
            _expected_npx_command(): '/bin/{0}'.format(_expected_npx_command()),
            'uvx': '/bin/uvx',
        }.get(name)

    monkeypatch.setattr(
        cli_module,
        'find_executable',
        _find_executable,
    )
    monkeypatch.setattr(
        cli_module,
        'load_template_text',
        lambda: '{"mcpServers":{"di-effect-ssot":{"command":"python"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        '_resolve_shared_overlay',
        lambda *_args, **_kwargs: {
            'mcpServers': {
                'context7': {'command': 'npx'},
                'markitdown': {'command': 'uvx'},
            }
        },
    )
    monkeypatch.setattr(
        cli_module,
        'resolve_clients',
        lambda *_args, **_kwargs: [{'key': 'junie', 'config_path': str(config_path)}],
    )
    monkeypatch.setattr(
        cli_module,
        'emit_line',
        lambda *parts, **_kwargs: emitted.append(' '.join(str(part) for part in parts)),
    )

    assert cli_module.doctor(None, repo_root_path=str(tmp_path), json_output=True) == 0

    payload = json.loads(emitted[-1])
    assert payload['managed_launchers'] == [_expected_npx_command(), 'uvx']
    assert payload['optional_launchers'] == ['docker']
    checks = {item['name']: item for item in payload['checks']}
    assert checks[_doctor_check_name(_expected_npx_command())]['ok'] is True
    assert checks[_doctor_check_name('uvx')]['ok'] is True
    assert checks[_doctor_check_name('docker')]['required'] is False
    assert checks[_doctor_check_name('docker')]['ok'] is False


def test_doctor_fails_when_local_client_config_needs_sanitization(monkeypatch, tmp_path):
    config_path = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    emitted = []
    _write_mcp_config(
        config_path,
        {
            'mcpServers': {
                'di-effect-ssot': {'command': 'python'},
                'memory': {
                    'command': _expected_npx_command(),
                    'args': ['-y', 'mcp-ai-memory@2.0.1'],
                    'env': {
                        'DATABASE_URL': 'sqlite:///var/tools/mcp/memory/memory.db',
                        'REDIS_URL': 'redis://127.0.0.1:6379/0',
                    },
                },
            }
        },
    )
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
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
        'emit_line',
        lambda *parts, **_kwargs: emitted.append(' '.join(str(part) for part in parts)),
    )
    monkeypatch.setattr(
        cli_module,
        'resolve_clients',
        lambda *_args, **_kwargs: [
            {'key': 'ai', 'config_path': str(config_path)},
        ],
    )

    assert cli_module.doctor(None, repo_root_path=str(tmp_path), json_output=True) == 1

    payload = json.loads(emitted[-1])
    failed = next(item for item in payload['checks'] if item['name'] == 'client_ai_config')
    assert failed['ok'] is False
    assert 'replace semantic memory with official server-memory' in failed['detail']


def test_doctor_fails_when_local_client_config_is_missing_desktop_commander(
    monkeypatch,
    tmp_path,
):
    config_path = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    emitted = []
    _write_mcp_config(
        config_path,
        {
            'mcpServers': {
                'di-effect-ssot': {'command': 'python'},
            }
        },
    )
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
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
        'emit_line',
        lambda *parts, **_kwargs: emitted.append(' '.join(str(part) for part in parts)),
    )
    monkeypatch.setattr(
        cli_module,
        'resolve_clients',
        lambda *_args, **_kwargs: [
            {'key': 'ai', 'config_path': str(config_path)},
        ],
    )

    assert cli_module.doctor(None, repo_root_path=str(tmp_path), json_output=True) == 1

    payload = json.loads(emitted[-1])
    failed = next(item for item in payload['checks'] if item['name'] == 'client_ai_config')
    assert failed['ok'] is False
    assert 'add desktop-commander' in failed['detail']


def test_doctor_fails_when_repo_local_ai_config_is_empty(monkeypatch, tmp_path):
    client_config = tmp_path / '.junie' / 'mcp' / 'mcp.json'
    repo_local_config = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    emitted = []
    _write_mcp_config(client_config, _valid_mcp_config())
    repo_local_config.parent.mkdir(parents=True, exist_ok=True)
    repo_local_config.write_text('', encoding='utf-8')

    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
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
        'emit_line',
        lambda *parts, **_kwargs: emitted.append(' '.join(str(part) for part in parts)),
    )
    monkeypatch.setattr(
        cli_module,
        'resolve_clients',
        lambda *_args, **_kwargs: [
            {'key': 'junie', 'config_path': str(client_config)},
        ],
    )

    assert cli_module.doctor(None, repo_root_path=str(tmp_path), json_output=True) == 1

    payload = json.loads(emitted[-1])
    failed = next(item for item in payload['checks'] if item['name'] == 'repo_local_ai_config')
    assert failed['ok'] is False
    assert failed['required'] is True
    assert 'is empty' in failed['detail']


def test_smoke_fails_fast_when_memory_db_path_is_not_canonical(monkeypatch, tmp_path):
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(
        cli_module,
        'resolve_config',
        lambda **_kwargs: (
            {
                'mcpServers': {
                    'memory-local': {
                        'command': 'npx',
                        'args': ['-y', 'mcp-ai-memory@2.0.1'],
                        'env': {'MEMORY_DB_PATH': str(tmp_path / 'memory.db')},
                    }
                }
            },
            str(tmp_path),
            'python',
        ),
    )
    monkeypatch.setattr(cli_module, '_mcp_available', lambda: True)
    monkeypatch.setattr(
        cli_module,
        'run_smoke_sync',
        lambda *_args, **_kwargs: pytest.fail('run_smoke_sync should not execute'),
    )
    with pytest.raises(
        SystemExit, match='Unsafe MCP memory storage config detected in smoke config'
    ):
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
        )


def test_smoke_fails_fast_when_sqlite_database_url_is_not_canonical(monkeypatch, tmp_path):
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'load_mcp_runtime_spec', lambda **_kwargs: _runtime_spec())
    monkeypatch.setattr(
        cli_module,
        'resolve_config',
        lambda **_kwargs: (
            {
                'mcpServers': {
                    'memory': {
                        'command': 'npx',
                        'args': ['-y', 'mcp-ai-memory@2.0.1'],
                        'env': {
                            'DATABASE_URL': 'sqlite:///{0}'.format(
                                tmp_path / 'scratch' / 'memory.db'
                            )
                        },
                    }
                }
            },
            str(tmp_path),
            'python',
        ),
    )
    monkeypatch.setattr(cli_module, '_mcp_available', lambda: True)
    monkeypatch.setattr(
        cli_module,
        'run_smoke_sync',
        lambda *_args, **_kwargs: pytest.fail('run_smoke_sync should not execute'),
    )
    with pytest.raises(
        SystemExit, match='Unsafe MCP memory storage config detected in smoke config'
    ):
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
        )


def test_mcp_available_returns_false_when_mcp_package_is_missing(monkeypatch):
    def _fake_find_spec(name: str):
        if name.startswith('mcp.'):
            raise ModuleNotFoundError("No module named 'mcp'")
        return object()

    monkeypatch.setattr(cli_module.importlib.util, 'find_spec', _fake_find_spec)
    assert cli_module._mcp_available() is False  # noqa: SLF001


def test_resolve_gate_required_servers_agentic_memory_plan():
    required = cli_module._resolve_gate_required_servers(  # noqa: SLF001
        'agentic-memory',
        'plan',
        None,
    )
    assert required == [
        'di-effect-ssot',
        'di-effect-runbook',
        'context7',
        'docs-mcp-server',
        'memory',
        'local-skills',
        'skills-search',
    ]


def test_resolve_gate_required_servers_data_platform_validate():
    required = cli_module._resolve_gate_required_servers(  # noqa: SLF001
        'agentic-verify',
        'validate',
        None,
    )
    assert required == [
        'di-effect-ssot',
        'di-effect-agents',
        'mysql',
        'mssql-reader',
        'duckdb',
    ]


def test_resolve_gate_required_servers_agentic_team_release():
    required = cli_module._resolve_gate_required_servers(  # noqa: SLF001
        'agentic-team',
        'release',
        None,
    )
    assert required == [
        'di-effect-agents',
        'di-effect-runbook',
        'youtrack',
    ]


def test_resolve_gate_required_servers_agentic_team_gitlab_release():
    required = cli_module._resolve_gate_required_servers(  # noqa: SLF001
        'agentic-team-gitlab',
        'release',
        None,
    )
    assert required == [
        'di-effect-agents',
        'di-effect-runbook',
        'gitlab',
    ]


def test_validate_assembly_returns_success_for_repo_config(monkeypatch):
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    assert (
        cli_module.validate_assembly(
            None,
            repo_root_path=str(_repo_root()),
            profile=None,
            json_output=True,
            check_env=False,
        )
        == 0
    )


def test_explain_profile_rejects_unknown_profile(monkeypatch):
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    with pytest.raises(SystemExit, match='Unknown MCP profile'):
        cli_module.explain_profile(
            None,
            repo_root_path=str(_repo_root()),
            profile='unknown',
            json_output=True,
        )


def test_gate_fails_when_required_servers_missing(monkeypatch, tmp_path):
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    monkeypatch.setattr(
        cli_module,
        'load_template_text',
        lambda: (
            '{'
            '"mcpServers":{'
            '"di-effect-ssot":{"command":"python"},'
            '"di-effect-agents":{"command":"python"}'
            '}'
            '}'
        ),
    )
    monkeypatch.setattr(cli_module, '_resolve_shared_overlay', lambda *_args, **_kwargs: {})
    assert (
        cli_module.gate(
            None,
            profile='data-platform',
            stage='validate',
            require_servers=None,
            strict=True,
            write_event=False,
            json_output=True,
        )
        == 1
    )


def test_gate_succeeds_and_writes_event(monkeypatch, tmp_path):
    event_path = tmp_path / 'events.jsonl'
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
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
    assert (
        cli_module.gate(
            None,
            profile='agentic-memory',
            stage='plan',
            require_servers=None,
            strict=True,
            event_log_path=str(event_path),
            json_output=True,
        )
        == 0
    )
    events = event_path.read_text(encoding='utf-8').strip().splitlines()
    assert events
    payload = json.loads(events[-1])
    assert payload['event'] == 'mcp_gate'
    assert payload['ok'] is True
    assert payload['stage'] == 'plan'
    assert payload['profile'] == 'agentic-memory'


def test_gate_fails_when_memory_db_path_is_not_canonical(monkeypatch, tmp_path):
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(cli_module, 'resolve_repo_root', lambda *_args: tmp_path)
    monkeypatch.setattr(cli_module, 'resolve_mcp_python', lambda *_args, **_kwargs: 'python')
    bad_payload = {
        'mcpServers': {
            'di-effect-ssot': {'command': 'python'},
            'di-effect-agents': {'command': 'python'},
            'memory-local': {
                'command': 'npx',
                'env': {'MEMORY_DB_PATH': str(tmp_path / 'memory.db')},
            },
        }
    }
    monkeypatch.setattr(
        cli_module,
        'load_template_text',
        lambda: json.dumps(bad_payload),
    )
    monkeypatch.setattr(cli_module, '_resolve_shared_overlay', lambda *_args, **_kwargs: {})
    assert (
        cli_module.gate(
            None,
            profile='default',
            stage='validate',
            require_servers=None,
            strict=True,
            write_event=False,
            json_output=True,
        )
        == 1
    )


def test_doctor_human_output_uses_report_sections(monkeypatch, tmp_path):
    config_path = tmp_path / '.junie' / 'mcp' / 'mcp.json'
    emitted = []
    _write_mcp_config(config_path, _valid_mcp_config())
    _patch_assembly_loader(monkeypatch)
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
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
    monkeypatch.setattr(
        cli_module,
        'emit_report',
        _capture_report(emitted),
    )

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
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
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
    monkeypatch.setattr(
        cli_module,
        'emit_report',
        _capture_report(emitted),
    )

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
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        cli_module,
        'emit_report',
        _capture_report(emitted),
    )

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
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        cli_module,
        'emit_report',
        _capture_report(emitted),
    )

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


def test_paths_human_output_uses_report(monkeypatch, tmp_path):
    emitted = []
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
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
    assert kwargs['report_type'] == 'mcp_paths'
    assert kwargs['report_title'] == 'MCP Paths'
    assert [section['title'] for section in kwargs['report_sections']] == ['Summary']


def test_list_clients_human_output_uses_report(monkeypatch, tmp_path):
    emitted = []
    monkeypatch.setattr(cli_module, 'apply_cli_options', lambda *args, **kwargs: None)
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
    assert kwargs['report_type'] == 'mcp_clients'
    assert kwargs['report_title'] == 'MCP Clients'
    assert [section['title'] for section in kwargs['report_sections']] == ['Clients']
