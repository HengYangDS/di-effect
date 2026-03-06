"""Tests for di_effect_tooling.mcp.cli."""

# ============================================================================
# Imports
# ============================================================================

import json
import subprocess

import pytest

from di_effect_tooling.mcp import cli as cli_module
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
        smoke_tool_calls=(),
    )


# ============================================================================
# Tests
# ============================================================================


def test_resolve_shared_overlay_raises_for_missing_shared_config(tmp_path):
    missing = tmp_path / 'missing.json'
    with pytest.raises(SystemExit, match='Shared MCP config not found'):
        cli_module._resolve_shared_overlay(
            str(tmp_path),
            'python',
            shared_config=str(missing),
            skip_shared=False,
            profile='default',
        )


def test_resolve_shared_overlay_raises_for_unknown_profile(tmp_path):
    with pytest.raises(SystemExit, match='Unknown MCP profile'):
        cli_module._resolve_shared_overlay(
            str(tmp_path),
            'python',
            shared_config=None,
            skip_shared=False,
            profile='unknown',
        )


def test_resolve_shared_overlay_gitlab_profile_uses_template(monkeypatch, tmp_path):
    monkeypatch.setattr(
        cli_module,
        'load_gitlab_shared_template_text',
        lambda: (
            '{"mcpServers":{"gitlab":{"command":"${MCP_PYTHON}","args":["--root","${REPO_ROOT}"]}}}'
        ),
    )
    payload = cli_module._resolve_shared_overlay(
        str(tmp_path),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='gitlab-first',
    )
    assert payload['mcpServers']['gitlab']['command'] == 'python'


def test_resolve_shared_overlay_default_profile_includes_memory_base(monkeypatch, tmp_path):
    monkeypatch.setattr(
        cli_module,
        'load_shared_template_text',
        lambda: '{"mcpServers":{"filesystem":{"command":"npx"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        'load_memory_base_shared_template_text',
        lambda: '{"mcpServers":{"memory":{"command":"npx"}}}',
    )
    payload = cli_module._resolve_shared_overlay(
        str(tmp_path),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='default',
    )
    servers = payload['mcpServers']
    assert 'filesystem' in servers
    assert 'memory' in servers


def test_resolve_shared_overlay_docs_memory_profile_merges_over_default(monkeypatch, tmp_path):
    monkeypatch.setattr(
        cli_module,
        'load_shared_template_text',
        lambda: (
            '{'
            '"mcpServers":{'
            '"filesystem":{"command":"npx","args":["@modelcontextprotocol/server-filesystem@2026.1.14"]}'
            '}'
            '}'
        ),
    )
    monkeypatch.setattr(
        cli_module,
        'load_memory_base_shared_template_text',
        lambda: (
            '{'
            '"mcpServers":{'
            '"memory":{"command":"npx","args":["@modelcontextprotocol/server-memory@2026.1.26"]},'
            '"memory-lite":{"command":"npx","args":["@modelcontextprotocol/server-memory@2026.1.26"]}'
            '}'
            '}'
        ),
    )
    monkeypatch.setattr(
        cli_module,
        'load_docs_shared_template_text',
        lambda: (
            '{"mcpServers":{"context7":{"command":"npx","args":["@upstash/context7-mcp@2.1.2"]}}}'
        ),
    )
    monkeypatch.setattr(
        cli_module,
        'load_memory_shared_template_text',
        lambda: '{"mcpServers":{"memory":{"command":"npx","args":["mcp-ai-memory@2.0.1"]}}}',
    )
    payload = cli_module._resolve_shared_overlay(
        str(tmp_path),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='docs-memory',
    )
    servers = payload['mcpServers']
    assert 'filesystem' in servers
    assert 'context7' in servers
    assert servers['memory']['args'] == ['mcp-ai-memory@2.0.1']


def test_resolve_shared_overlay_agentic_memory_profile_adds_skills(monkeypatch, tmp_path):
    monkeypatch.setattr(
        cli_module,
        'load_shared_template_text',
        lambda: '{"mcpServers":{"filesystem":{"command":"npx"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        'load_memory_base_shared_template_text',
        lambda: '{"mcpServers":{"memory":{"command":"npx"},"memory-lite":{"command":"npx"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        'load_docs_shared_template_text',
        lambda: '{"mcpServers":{"context7":{"command":"npx"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        'load_memory_shared_template_text',
        lambda: '{"mcpServers":{"memory-local":{"command":"npx"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        'load_skills_shared_template_text',
        lambda: '{"mcpServers":{"local-skills":{"command":"npx"}}}',
    )
    payload = cli_module._resolve_shared_overlay(
        str(tmp_path),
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


def test_resolve_shared_overlay_agentic_team_profile_adds_youtrack(monkeypatch, tmp_path):
    monkeypatch.setattr(
        cli_module,
        'load_shared_template_text',
        lambda: '{"mcpServers":{"filesystem":{"command":"npx"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        'load_memory_base_shared_template_text',
        lambda: '{"mcpServers":{"memory":{"command":"npx"},"memory-lite":{"command":"npx"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        'load_docs_shared_template_text',
        lambda: '{"mcpServers":{"context7":{"command":"npx"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        'load_memory_shared_template_text',
        lambda: '{"mcpServers":{"memory-local":{"command":"npx"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        'load_skills_shared_template_text',
        lambda: '{"mcpServers":{"local-skills":{"command":"npx"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        'load_youtrack_shared_template_text',
        lambda: '{"mcpServers":{"youtrack":{"command":"npx"}}}',
    )
    payload = cli_module._resolve_shared_overlay(
        str(tmp_path),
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


def test_resolve_shared_overlay_data_platform_profile_merges_over_default(monkeypatch, tmp_path):
    monkeypatch.setattr(
        cli_module,
        'load_shared_template_text',
        lambda: (
            '{'
            '"mcpServers":{'
            '"filesystem":{"command":"npx","args":["@modelcontextprotocol/server-filesystem@2026.1.14"]}'
            '}'
            '}'
        ),
    )
    monkeypatch.setattr(
        cli_module,
        'load_memory_base_shared_template_text',
        lambda: '{"mcpServers":{"memory":{"command":"npx"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        'load_data_platform_shared_template_text',
        lambda: (
            '{'
            '"mcpServers":{'
            '"mysql":{"command":"npx","args":["@marcelo-ochoa/server-mysql@1.0.5"]},'
            '"duckdb":{"command":"uvx","args":["mcp-server-motherduck==1.0.2"]}'
            '}'
            '}'
        ),
    )
    payload = cli_module._resolve_shared_overlay(
        str(tmp_path),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='data-platform',
    )
    servers = payload['mcpServers']
    assert 'filesystem' in servers
    assert 'mysql' in servers
    assert 'duckdb' in servers


def test_resolve_shared_overlay_agentic_verify_alias(monkeypatch, tmp_path):
    monkeypatch.setattr(cli_module, 'load_shared_template_text', lambda: None)
    monkeypatch.setattr(
        cli_module,
        'load_memory_base_shared_template_text',
        lambda: '{"mcpServers":{"memory":{"command":"npx"}}}',
    )
    monkeypatch.setattr(
        cli_module,
        'load_data_platform_shared_template_text',
        lambda: '{"mcpServers":{"mysql":{"command":"npx"}}}',
    )
    payload = cli_module._resolve_shared_overlay(
        str(tmp_path),
        'python',
        shared_config=None,
        skip_shared=False,
        profile='agentic-verify',
    )
    assert 'mysql' in payload['mcpServers']


def test_install_auto_resolves_all_pycharm_servers_for_non_default_profile(monkeypatch, tmp_path):
    captured = {}

    def _capture_pycharm_servers(value, *_args, **_kwargs):
        captured['pycharm_servers'] = value
        return ['di-effect-ssot']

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
    monkeypatch.setattr(cli_module, 'merge_mcp_config_file', lambda *args, **kwargs: None)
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


def test_install_fails_fast_when_shared_config_path_missing(monkeypatch, tmp_path):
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


def test_render_fails_fast_when_shared_config_path_missing(monkeypatch, tmp_path):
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
    config_parent = tmp_path / '.junie' / 'mcp'
    config_parent.mkdir(parents=True)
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
            {'key': 'junie', 'config_path': str(config_parent / 'mcp.json')},
        ],
    )
    assert cli_module.doctor(None, repo_root_path=str(tmp_path), json_output=True) == 0


def test_doctor_strict_fails_when_optional_check_is_missing(monkeypatch, tmp_path):
    config_parent = tmp_path / '.junie' / 'mcp'
    config_parent.mkdir(parents=True)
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
            {'key': 'junie', 'config_path': str(config_parent / 'mcp.json')},
        ],
    )
    assert cli_module.doctor(None, repo_root_path=str(tmp_path), json_output=True, strict=True) == 1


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
    with pytest.raises(SystemExit, match='Unsafe MCP MEMORY_DB_PATH detected in smoke config'):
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


def test_gate_fails_when_required_servers_missing(monkeypatch, tmp_path):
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
                'docs-mcp-server': {'url': 'http://localhost:6280/sse'},
                'memory': {'command': 'npx'},
                'local-skills': {'command': 'npx'},
                'skills-search': {'url': 'https://skills-sh.run.mcp.com.ai/mcp'},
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
