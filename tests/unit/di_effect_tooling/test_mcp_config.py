"""Tests for di_effect_tooling.mcp.runtime.config."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.mcp.runtime.config import _build_template_vars
from di_effect_tooling.mcp.runtime.config import load_repo_example_template_env_values
from di_effect_tooling.mcp.runtime.config import merge_mcp_config
from di_effect_tooling.mcp.runtime.config import normalize_mcp_payload_for_host
from di_effect_tooling.mcp.runtime.config import render_template
from di_effect_tooling.mcp.runtime.config import render_template_text
from di_effect_tooling.mcp.runtime.config import sanitize_local_client_mcp_payload
from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec

# ============================================================================
# Tests
# ============================================================================


def _runtime_spec(
    *,
    wrapper_commands=None,
    windows_wrapper_suffix='.cmd',
    windows_preserve_suffixes=None,
    posix_strip_suffixes=None,
) -> McpRuntimeSpec:
    return McpRuntimeSpec.from_mapping(
        {
            'mcp_version': 'mcp>=1.0.0',
            'default_timeout': 20,
            'repo_packages': [],
            'runtime_import_checks': [],
            'runtime_attr_checks': [],
            'default_server_names': ['di-effect-ssot'],
            'doctor_optional_executables': ['docker'],
            'host_command_policy': {
                'wrapper_commands': wrapper_commands
                or ['bunx', 'npx', 'npm', 'pnpm', 'yarn', 'yarnpkg'],
                'windows_wrapper_suffix': windows_wrapper_suffix,
                'windows_preserve_suffixes': windows_preserve_suffixes
                or ['.bat', '.cmd', '.com', '.exe', '.ps1'],
                'posix_strip_suffixes': posix_strip_suffixes or ['.bat', '.cmd'],
            },
            'smoke_tool_calls': [],
        }
    )


def test_render_template_text_accepts_utf8_bom():
    template = '\ufeff{"mcpServers":{"ssot":{"command":"${MCP_PYTHON}","args":["${REPO_ROOT}"]}}}'
    payload = render_template_text(template, 'C:/repo', 'python')
    server = payload['mcpServers']['ssot']
    assert server['command'] == 'python'
    assert server['args'] == ['C:/repo']


def test_render_template_reads_utf8_sig_file(tmp_path: Path):
    template_path = tmp_path / 'template.json'
    template_path.write_text(
        '{"mcpServers":{"ssot":{"command":"${MCP_PYTHON}"}}}',
        encoding='utf-8-sig',
    )
    payload = render_template(template_path, 'C:/repo', 'python')
    assert payload['mcpServers']['ssot']['command'] == 'python'


def test_build_template_vars_sets_default_skills_dir(monkeypatch):
    monkeypatch.delenv('SKILLS_DIR', raising=False)
    mapping = _build_template_vars('C:/repo', 'python')
    assert mapping['SKILLS_DIR'] == 'C:/repo/skills'


def test_build_template_vars_honors_skills_dir_env(monkeypatch):
    monkeypatch.setenv('SKILLS_DIR', 'D:/custom/skills')
    mapping = _build_template_vars('C:/repo', 'python')
    assert mapping['SKILLS_DIR'] == 'D:/custom/skills'


def test_build_template_vars_sets_default_memory_db_path(monkeypatch):
    monkeypatch.delenv('MEMORY_DB_PATH', raising=False)
    mapping = _build_template_vars('C:/repo', 'python')
    assert mapping['MEMORY_DB_PATH'] == 'C:/repo/var/tools/mcp/memory/memory.db'


def test_build_template_vars_honors_memory_db_path_env(monkeypatch):
    monkeypatch.setenv('MEMORY_DB_PATH', 'D:/custom/memory.db')
    mapping = _build_template_vars('C:/repo', 'python')
    assert mapping['MEMORY_DB_PATH'] == 'D:/custom/memory.db'


def test_build_template_vars_omits_memory_backend_urls_when_env_missing(monkeypatch):
    monkeypatch.delenv('DATABASE_URL', raising=False)
    monkeypatch.delenv('REDIS_URL', raising=False)
    mapping = _build_template_vars('C:/repo', 'python')
    assert 'DATABASE_URL' not in mapping
    assert 'REDIS_URL' not in mapping


def test_build_template_vars_honors_memory_backend_url_envs(monkeypatch):
    monkeypatch.setenv('DATABASE_URL', 'postgresql://localhost:15432/custom')
    monkeypatch.setenv('REDIS_URL', 'redis://localhost:16379/1')
    mapping = _build_template_vars('C:/repo', 'python')
    assert mapping['DATABASE_URL'] == 'postgresql://localhost:15432/custom'
    assert mapping['REDIS_URL'] == 'redis://localhost:16379/1'


def test_build_template_vars_loads_memory_backend_urls_from_tools_env_file(
    monkeypatch,
    tmp_path: Path,
):
    monkeypatch.delenv('DATABASE_URL', raising=False)
    monkeypatch.delenv('REDIS_URL', raising=False)
    tools_env = tmp_path / '.config' / 'env' / 'tools'
    tools_env.mkdir(parents=True)
    (tools_env / '.env.tools.local').write_text(
        '\n'.join(
            (
                'DATABASE_URL=sqlite:///tmp/memory.db',
                'REDIS_URL=redis://localhost:6379/0',
            )
        ),
        encoding='utf-8',
    )
    mapping = _build_template_vars(str(tmp_path), 'python')
    assert mapping['DATABASE_URL'] == 'sqlite:///tmp/memory.db'
    assert mapping['REDIS_URL'] == 'redis://localhost:6379/0'


def test_build_template_vars_prefers_tools_env_values_over_process_env(
    monkeypatch,
    tmp_path: Path,
):
    monkeypatch.setenv('YOUTRACK_MCP_URL', 'http://process-env:8081/mcp')
    monkeypatch.setenv('YOUTRACK_MCP_AUTH_HEADER', 'Bearer process-secret')
    tools_env = tmp_path / '.config' / 'env' / 'tools'
    tools_env.mkdir(parents=True)
    (tools_env / '.env.tools.local').write_text(
        '\n'.join(
            (
                'YOUTRACK_MCP_URL=http://repo-local:8081/mcp',
                'YOUTRACK_MCP_AUTH_HEADER=Bearer repo-local-secret',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    mapping = _build_template_vars(str(tmp_path), 'python')

    assert mapping['YOUTRACK_MCP_URL'] == 'http://repo-local:8081/mcp'
    assert mapping['YOUTRACK_MCP_AUTH_HEADER'] == 'Bearer repo-local-secret'


def test_build_template_vars_canonicalizes_local_youtrack_runtime_values(tmp_path: Path):
    tools_env = tmp_path / '.config' / 'env' / 'tools'
    tools_env.mkdir(parents=True)
    (tools_env / '.env.tools.local').write_text(
        '\n'.join(
            (
                'DI_EFFECT_YOUTRACK_PORT=8080',
                'DI_EFFECT_YOUTRACK_TOKEN=repo-local-token',
                'YOUTRACK_MCP_URL=http://localhost:8081/mcp',
                'YOUTRACK_MCP_AUTH_HEADER=__SET_ME__',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    mapping = _build_template_vars(str(tmp_path), 'python')

    assert mapping['YOUTRACK_MCP_URL'] == 'http://localhost:8080/mcp'
    assert mapping['YOUTRACK_MCP_AUTH_HEADER'] == 'Bearer repo-local-token'


def test_build_template_vars_falls_back_to_primary_tools_local_when_task_missing_local(
    monkeypatch,
    tmp_path: Path,
):
    primary_root = tmp_path / 'di-effect'
    task_root = tmp_path / 'di-effect-task-demo'
    primary_tools_env = primary_root / '.config' / 'env' / 'tools'
    task_tools_env = task_root / '.config' / 'env' / 'tools'
    primary_tools_env.mkdir(parents=True)
    task_tools_env.mkdir(parents=True)
    (primary_tools_env / '.env.tools.local').write_text(
        '\n'.join(
            (
                'DI_EFFECT_YOUTRACK_PORT=8080',
                'DI_EFFECT_YOUTRACK_TOKEN=repo-local-token',
                'YOUTRACK_MCP_URL=http://localhost:8081/mcp',
                'YOUTRACK_MCP_AUTH_HEADER=__SET_ME__',
            )
        )
        + '\n',
        encoding='utf-8',
    )
    (task_tools_env / '.env.tools.example').write_text(
        'YOUTRACK_MCP_URL=http://tracked-example:8081/mcp\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(
        'di_effect_tooling.repo.env._resolve_primary_worktree_root',
        lambda _root: primary_root.resolve(),
    )

    mapping = _build_template_vars(str(task_root), 'python')

    assert mapping['YOUTRACK_MCP_URL'] == 'http://localhost:8080/mcp'
    assert mapping['YOUTRACK_MCP_AUTH_HEADER'] == 'Bearer repo-local-token'


def test_normalize_mcp_payload_for_host_rewrites_windows_npx_wrappers():
    payload = {
        'mcpServers': {
            'filesystem': {'command': 'npx', 'args': ['-y', 'pkg']},
            'github': {'command': 'python'},
        }
    }

    normalized = normalize_mcp_payload_for_host(
        payload,
        windows=True,
        runtime_spec=_runtime_spec(),
    )

    assert normalized['mcpServers']['filesystem']['command'] == 'npx.cmd'
    assert normalized['mcpServers']['github']['command'] == 'python'
    assert payload['mcpServers']['filesystem']['command'] == 'npx'


def test_normalize_mcp_payload_for_host_strips_windows_wrappers_on_posix():
    payload = {'mcpServers': {'filesystem': {'command': 'npx.cmd'}}}

    normalized = normalize_mcp_payload_for_host(
        payload,
        windows=False,
        runtime_spec=_runtime_spec(),
    )

    assert normalized['mcpServers']['filesystem']['command'] == 'npx'
    assert payload['mcpServers']['filesystem']['command'] == 'npx.cmd'


def test_normalize_mcp_payload_for_host_preserves_non_windows_payload():
    payload = {'mcpServers': {'filesystem': {'command': 'npx'}}}

    normalized = normalize_mcp_payload_for_host(
        payload,
        windows=False,
        runtime_spec=_runtime_spec(),
    )

    assert normalized is payload


def test_normalize_mcp_payload_for_host_uses_runtime_policy():
    payload = {
        'mcpServers': {
            'filesystem': {'command': 'pnpm'},
            'github': {'command': 'npx'},
        }
    }

    normalized = normalize_mcp_payload_for_host(
        payload,
        windows=True,
        runtime_spec=_runtime_spec(
            wrapper_commands=['pnpm'],
            windows_wrapper_suffix='.bat',
            windows_preserve_suffixes=['.bat', '.exe'],
            posix_strip_suffixes=['.bat'],
        ),
    )

    assert normalized['mcpServers']['filesystem']['command'] == 'pnpm.bat'
    assert normalized['mcpServers']['github']['command'] == 'npx'


def test_build_template_vars_resolves_repo_relative_mcp_paths_from_tools_env_file(
    monkeypatch,
    tmp_path: Path,
):
    monkeypatch.delenv('SKILLS_DIR', raising=False)
    monkeypatch.delenv('MEMORY_DB_PATH', raising=False)
    tools_env = tmp_path / '.config' / 'env' / 'tools'
    tools_env.mkdir(parents=True)
    (tools_env / '.env.tools.local').write_text(
        '\n'.join(
            (
                'SKILLS_DIR=skills',
                'MEMORY_DB_PATH=var/tools/mcp/memory/custom.db',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    mapping = _build_template_vars(str(tmp_path), 'python')
    assert mapping['SKILLS_DIR'].endswith('/skills')
    assert mapping['MEMORY_DB_PATH'].endswith('/var/tools/mcp/memory/custom.db')


def test_build_template_vars_loads_data_platform_values_from_tools_env_file(
    monkeypatch,
    tmp_path: Path,
):
    monkeypatch.delenv('DI_EFFECT_IT_MYSQL_HOST', raising=False)
    monkeypatch.delenv('DI_EFFECT_IT_MYSQL_PORT', raising=False)
    monkeypatch.delenv('DI_EFFECT_IT_MYSQL_DATABASE', raising=False)
    monkeypatch.delenv('DI_EFFECT_IT_MYSQL_USER', raising=False)
    monkeypatch.delenv('DI_EFFECT_IT_MYSQL_PASSWORD', raising=False)
    monkeypatch.delenv('DI_EFFECT_IT_MSSQL_DSN', raising=False)
    monkeypatch.delenv('DI_EFFECT_IT_DUCKDB_PATH', raising=False)
    tools_env = tmp_path / '.config' / 'env' / 'tools'
    tools_env.mkdir(parents=True)
    (tools_env / '.env.tools.local').write_text(
        '\n'.join(
            (
                'DI_EFFECT_IT_MYSQL_HOST=mysql',
                'DI_EFFECT_IT_MYSQL_PORT=3306',
                'DI_EFFECT_IT_MYSQL_DATABASE=warehouse',
                'DI_EFFECT_IT_MYSQL_USER=reader',
                'DI_EFFECT_IT_MYSQL_PASSWORD=secret',
                'DI_EFFECT_IT_MSSQL_DSN=Driver=ODBC Driver 17 for SQL Server;Server=sqlhost,1433;Database=warehouse;UID=reader;PWD=secret',
                'DI_EFFECT_IT_DUCKDB_PATH=./var/data/duckdb/warehouse.duckdb',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    mapping = _build_template_vars(str(tmp_path), 'python')
    assert mapping['DI_EFFECT_IT_MYSQL_CONNECTION_STRING'] == 'mysql:3306/warehouse'
    assert mapping['DI_EFFECT_IT_MYSQL_USER'] == 'reader'
    assert mapping['DI_EFFECT_IT_MYSQL_PASSWORD'] == 'secret'
    assert mapping['DI_EFFECT_IT_MSSQL_SERVER_NAME'] == 'sqlhost,1433'
    assert mapping['DI_EFFECT_IT_MSSQL_DATABASE_NAME'] == 'warehouse'
    assert mapping['DI_EFFECT_IT_MSSQL_SQL_AUTH_MODE'] == 'sql'
    assert mapping['DI_EFFECT_IT_MSSQL_USERNAME'] == 'reader'
    assert mapping['DI_EFFECT_IT_MSSQL_PASSWORD'] == 'secret'
    assert mapping['DI_EFFECT_IT_DUCKDB_PATH'].endswith('/var/data/duckdb/warehouse.duckdb')


def test_build_template_vars_falls_back_to_integration_example_when_tools_env_missing(
    monkeypatch,
    tmp_path: Path,
):
    monkeypatch.delenv('DI_EFFECT_IT_MYSQL_HOST', raising=False)
    monkeypatch.delenv('DI_EFFECT_IT_MYSQL_PORT', raising=False)
    monkeypatch.delenv('DI_EFFECT_IT_MYSQL_DATABASE', raising=False)
    monkeypatch.delenv('DI_EFFECT_IT_MYSQL_USER', raising=False)
    monkeypatch.delenv('DI_EFFECT_IT_MYSQL_PASSWORD', raising=False)
    integration_env = tmp_path / '.config' / 'env' / 'integration'
    integration_env.mkdir(parents=True)
    (integration_env / '.env.integration.local').write_text(
        '\n'.join(
            (
                'DI_EFFECT_IT_MYSQL_HOST=integration-local',
                'DI_EFFECT_IT_MYSQL_PORT=4406',
                'DI_EFFECT_IT_MYSQL_DATABASE=local_db',
                'DI_EFFECT_IT_MYSQL_USER=local-user',
                'DI_EFFECT_IT_MYSQL_PASSWORD=local-secret',
            )
        )
        + '\n',
        encoding='utf-8',
    )
    (integration_env / '.env.integration.example').write_text(
        '\n'.join(
            (
                'DI_EFFECT_IT_MYSQL_HOST=mysql',
                'DI_EFFECT_IT_MYSQL_PORT=3306',
                'DI_EFFECT_IT_MYSQL_DATABASE=warehouse',
                'DI_EFFECT_IT_MYSQL_USER=reader',
                'DI_EFFECT_IT_MYSQL_PASSWORD=secret',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    mapping = _build_template_vars(str(tmp_path), 'python')

    assert mapping['DI_EFFECT_IT_MYSQL_CONNECTION_STRING'] == 'mysql:3306/warehouse'
    assert mapping['DI_EFFECT_IT_MYSQL_USER'] == 'reader'
    assert mapping['DI_EFFECT_IT_MYSQL_PASSWORD'] == 'secret'


def test_load_repo_example_template_env_values_ignores_local_and_process_overrides(
    monkeypatch,
    tmp_path: Path,
):
    monkeypatch.setenv('DATABASE_URL', 'postgresql://process/override')
    tools_env = tmp_path / '.config' / 'env' / 'tools'
    tools_env.mkdir(parents=True)
    (tools_env / '.env.tools.local').write_text(
        'DATABASE_URL=postgresql://local/override\n',
        encoding='utf-8',
    )
    (tools_env / '.env.tools.example').write_text(
        'DATABASE_URL=sqlite:///tracked-example.db\n',
        encoding='utf-8',
    )

    mapping = load_repo_example_template_env_values(tmp_path)

    assert mapping['DATABASE_URL'] == 'sqlite:///tracked-example.db'


def test_merge_mcp_config_requires_overlay_mcpservers():
    with pytest.raises(TypeError, match='must define object field "mcpServers"'):
        merge_mcp_config({}, {}, overwrite=True)


def test_merge_mcp_config_rejects_invalid_existing_mcpservers():
    with pytest.raises(TypeError, match='Existing MCP config field "mcpServers" must be an object'):
        merge_mcp_config({'mcpServers': []}, {'mcpServers': {'x': {'command': 'python'}}})


def test_merge_mcp_config_rejects_non_string_server_names():
    with pytest.raises(TypeError, match='server names must be non-empty strings'):
        merge_mcp_config({}, {'mcpServers': {1: {'command': 'python'}}})


def test_sanitize_local_client_mcp_payload_replaces_semantic_memory_and_preserves_desktop_commander():
    payload = {
        'mcpServers': {
            'memory': {
                'command': 'npx',
                'args': ['-y', 'mcp-ai-memory@2.0.1'],
                'env': {'DATABASE_URL': 'sqlite:///var/tools/mcp/memory/memory.db'},
            },
            'memory-lite': {
                'command': 'npx',
                'args': ['-y', '@modelcontextprotocol/server-memory@2026.1.26'],
                '_meta': {'description': 'Fallback memory', 'priority': 'P2'},
            },
            'desktop-commander': {
                'command': 'npx',
                'args': ['-y', '@wonderwhy-er/desktop-commander@0.2.37'],
            },
            'filesystem': {'command': 'npx'},
        }
    }

    sanitized = sanitize_local_client_mcp_payload(payload)

    assert sanitized is not None
    assert sanitized['mcpServers']['memory']['args'] == [
        '-y',
        '@modelcontextprotocol/server-memory@2026.1.26',
    ]
    assert sanitized['mcpServers']['memory']['_meta'] == {
        'description': 'Local-client fallback memory endpoint replacing semantic memory.',
        'priority': 'P1',
    }
    assert 'env' not in sanitized['mcpServers']['memory']
    assert (
        sanitized['mcpServers']['desktop-commander'] == payload['mcpServers']['desktop-commander']
    )
    assert payload['mcpServers']['memory']['args'] == ['-y', 'mcp-ai-memory@2.0.1']


def test_sanitize_local_client_mcp_payload_returns_none_for_none():
    assert sanitize_local_client_mcp_payload(None) is None
