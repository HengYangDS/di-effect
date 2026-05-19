"""Tests for di_effect_tooling.mcp.runtime.configuration.payload."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.mcp.runtime.configuration.payload.templates as env_module
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.configuration.payload.host_commands import (
    normalize_mcp_payload_for_host,
)
from di_effect_tooling.mcp.runtime.configuration.payload.payloads import merge_mcp_config
from di_effect_tooling.mcp.runtime.configuration.payload.templates import build_template_vars
from di_effect_tooling.mcp.runtime.configuration.payload.templates import (
    load_repo_example_template_env_values,
)
from di_effect_tooling.mcp.runtime.configuration.payload.templates import render_template
from di_effect_tooling.mcp.runtime.configuration.payload.templates import render_template_text
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.model import McpRuntimeSpec

# ============================================================================
# Test Data
# ============================================================================

_HOST_COMMAND_POLICY = {
    'wrapper_commands': ['bunx', 'npx', 'npm', 'pnpm', 'yarn', 'yarnpkg'],
    'windows_wrapper_suffix': '.cmd',
    'windows_preserve_suffixes': ['.bat', '.cmd', '.com', '.exe', '.ps1'],
    'posix_strip_suffixes': ['.bat', '.cmd'],
}
_DATA_PLATFORM_ENV_KEYS = (
    'DI_EFFECT_IT_MYSQL_HOST',
    'DI_EFFECT_IT_MYSQL_PORT',
    'DI_EFFECT_IT_MYSQL_DATABASE',
    'DI_EFFECT_IT_MYSQL_USER',
    'DI_EFFECT_IT_MYSQL_PASSWORD',
    'DI_EFFECT_IT_MSSQL_DSN',
    'DI_EFFECT_IT_DUCKDB_PATH',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _runtime_spec(
    *,
    wrapper_commands: object = None,
    windows_wrapper_suffix: object = '.cmd',
    windows_preserve_suffixes: object = None,
    posix_strip_suffixes: object = None,
) -> McpRuntimeSpec:
    host_command_policy = dict(_HOST_COMMAND_POLICY)
    overrides = {
        'wrapper_commands': wrapper_commands,
        'windows_wrapper_suffix': windows_wrapper_suffix,
        'windows_preserve_suffixes': windows_preserve_suffixes,
        'posix_strip_suffixes': posix_strip_suffixes,
    }
    host_command_policy.update(
        {key: value for key, value in overrides.items() if value is not None}
    )
    return McpRuntimeSpec.from_mapping(
        {
            'mcp_version': 'mcp>=1.0.0',
            'default_timeout': 20,
            'repo_packages': [],
            'runtime_import_checks': [],
            'runtime_attr_checks': [],
            'default_server_names': ['di-effect-ssot'],
            'doctor_optional_executables': ['docker'],
            'host_command_policy': host_command_policy,
            'smoke_tool_calls': [],
        }
    )


def _write_repo_env(root: Path, rel_dir: str, filename: str, *lines: str) -> Path:
    env_dir = root / '.config' / 'env' / rel_dir
    env_dir.mkdir(parents=True, exist_ok=True)
    path = env_dir / filename
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return path


def _write_tools_env(root: Path, filename: str, *lines: str) -> Path:
    return _write_repo_env(root, 'tools', filename, *lines)


def _clear_env(monkeypatch: pytest.MonkeyPatch, *names: str) -> None:
    for name in names:
        monkeypatch.delenv(name, raising=False)


# ============================================================================
# Tests
# ============================================================================


def test_render_template_text_rejects_utf8_bom() -> None:
    template = '\ufeff{"mcpServers":{"ssot":{"command":"${MCP_PYTHON}","args":["${REPO_ROOT}"]}}}'
    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        render_template_text(template, 'C:/repo', 'python')


def test_render_template_reads_utf8_file(tmp_path: Path) -> None:
    template_path = tmp_path / 'template.json'
    template_path.write_text(
        '{"mcpServers":{"ssot":{"command":"${MCP_PYTHON}"}}}',
        encoding='utf-8',
    )
    payload = render_template(template_path, 'C:/repo', 'python')
    assert payload['mcpServers']['ssot']['command'] == 'python'


@pytest.mark.parametrize(
    ('name', 'expected'),
    [
        ('SKILLS_DIR', 'C:/repo/skills'),
        ('MEMORY_DB_PATH', 'C:/repo/var/tools/mcp/memory/memory.db'),
    ],
)
def test_build_template_vars_sets_default_repo_paths(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    expected: str,
) -> None:
    monkeypatch.delenv(name, raising=False)
    mapping = build_template_vars('C:/repo', 'python')
    assert mapping[name] == expected


@pytest.mark.parametrize(
    ('name', 'value'),
    [
        ('SKILLS_DIR', 'D:/custom/skills'),
        ('MEMORY_DB_PATH', 'D:/custom/memory.db'),
    ],
)
def test_build_template_vars_honors_repo_path_env(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    value: str,
) -> None:
    monkeypatch.setenv(name, value)
    mapping = build_template_vars('C:/repo', 'python')
    assert mapping[name] == value


def test_build_template_vars_omits_memory_backend_urls_when_env_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv('DATABASE_URL', raising=False)
    monkeypatch.delenv('REDIS_URL', raising=False)
    mapping = build_template_vars('C:/repo', 'python')
    assert 'DATABASE_URL' not in mapping
    assert 'REDIS_URL' not in mapping


def test_build_template_vars_honors_memory_backend_url_envs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv('DATABASE_URL', 'postgresql://localhost:15432/custom')
    monkeypatch.setenv('REDIS_URL', 'redis://localhost:16379/1')
    mapping = build_template_vars('C:/repo', 'python')
    assert mapping['DATABASE_URL'] == 'postgresql://localhost:15432/custom'
    assert mapping['REDIS_URL'] == 'redis://localhost:16379/1'


def test_build_template_vars_loads_memory_backend_urls_from_tools_env_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _clear_env(monkeypatch, 'DATABASE_URL', 'REDIS_URL')
    _write_tools_env(
        tmp_path,
        '.env.tools.local',
        'DATABASE_URL=sqlite:///tmp/memory.db',
        'REDIS_URL=redis://localhost:6379/0',
    )
    mapping = build_template_vars(str(tmp_path), 'python')
    assert mapping['DATABASE_URL'] == 'sqlite:///tmp/memory.db'
    assert mapping['REDIS_URL'] == 'redis://localhost:6379/0'


def test_build_template_vars_prefers_tools_env_values_over_process_env(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('DATABASE_URL', 'postgresql://process-env/override')
    _write_tools_env(
        tmp_path,
        '.env.tools.local',
        'DATABASE_URL=sqlite:///repo-local.db',
    )

    mapping = build_template_vars(str(tmp_path), 'python')

    assert mapping['DATABASE_URL'] == 'sqlite:///repo-local.db'


def test_build_template_vars_loads_direct_template_values_from_tools_env_file(
    tmp_path: Path,
) -> None:
    _write_tools_env(
        tmp_path,
        '.env.tools.local',
        'DATABASE_URL=sqlite:///repo-local.db',
        'REDIS_URL=redis://localhost:6380/1',
    )

    mapping = build_template_vars(str(tmp_path), 'python')

    assert mapping['DATABASE_URL'] == 'sqlite:///repo-local.db'
    assert mapping['REDIS_URL'] == 'redis://localhost:6380/1'


def test_build_template_vars_falls_back_to_primary_tools_local_when_task_missing_local(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    primary_root = tmp_path / 'di-effect'
    task_root = tmp_path / 'di-effect-task-demo'
    _write_tools_env(primary_root, '.env.tools.local', 'DATABASE_URL=sqlite:///primary-local.db')
    _write_tools_env(task_root, '.env.tools.example', 'DATABASE_URL=sqlite:///tracked-example.db')

    monkeypatch.setattr(
        'di_effect_tooling.repo.env.resolution._resolve_primary_worktree_root',
        lambda _root: primary_root.resolve(),
    )

    mapping = build_template_vars(str(task_root), 'python')

    assert mapping['DATABASE_URL'] == 'sqlite:///primary-local.db'


def test_normalize_mcp_payload_for_host_rewrites_windows_npx_wrappers() -> None:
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


def test_normalize_mcp_payload_for_host_strips_windows_wrappers_on_posix() -> None:
    payload = {'mcpServers': {'filesystem': {'command': 'npx.cmd'}}}

    normalized = normalize_mcp_payload_for_host(
        payload,
        windows=False,
        runtime_spec=_runtime_spec(),
    )

    assert normalized['mcpServers']['filesystem']['command'] == 'npx'
    assert payload['mcpServers']['filesystem']['command'] == 'npx.cmd'


def test_normalize_mcp_payload_for_host_preserves_non_windows_payload() -> None:
    payload = {'mcpServers': {'filesystem': {'command': 'npx'}}}

    normalized = normalize_mcp_payload_for_host(
        payload,
        windows=False,
        runtime_spec=_runtime_spec(),
    )

    assert normalized is payload


def test_normalize_mcp_payload_for_host_uses_runtime_policy() -> None:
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
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _clear_env(monkeypatch, 'SKILLS_DIR', 'MEMORY_DB_PATH')
    _write_tools_env(
        tmp_path,
        '.env.tools.local',
        'SKILLS_DIR=skills',
        'MEMORY_DB_PATH=var/tools/mcp/memory/custom.db',
    )

    mapping = build_template_vars(str(tmp_path), 'python')
    assert mapping['SKILLS_DIR'].endswith('/skills')
    assert mapping['MEMORY_DB_PATH'].endswith('/var/tools/mcp/memory/custom.db')


def test_build_template_vars_loads_data_platform_values_from_tools_env_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _clear_env(monkeypatch, *_DATA_PLATFORM_ENV_KEYS)
    _write_tools_env(
        tmp_path,
        '.env.tools.local',
        'DI_EFFECT_IT_MYSQL_HOST=mysql',
        'DI_EFFECT_IT_MYSQL_PORT=3306',
        'DI_EFFECT_IT_MYSQL_DATABASE=warehouse',
        'DI_EFFECT_IT_MYSQL_USER=reader',
        'DI_EFFECT_IT_MYSQL_PASSWORD=secret',
        'DI_EFFECT_IT_MSSQL_DSN=Driver=ODBC Driver 17 for SQL Server;'
        'Server=sqlhost,1433;Database=warehouse;UID=reader;PWD=secret',
        'DI_EFFECT_IT_DUCKDB_PATH=./var/data/duckdb/warehouse.duckdb',
    )

    mapping = build_template_vars(str(tmp_path), 'python')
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
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _clear_env(monkeypatch, *_DATA_PLATFORM_ENV_KEYS)
    _write_repo_env(
        tmp_path,
        'integration',
        '.env.integration.local',
        'DI_EFFECT_IT_MYSQL_HOST=integration-local',
        'DI_EFFECT_IT_MYSQL_PORT=4406',
        'DI_EFFECT_IT_MYSQL_DATABASE=local_db',
        'DI_EFFECT_IT_MYSQL_USER=local-user',
        'DI_EFFECT_IT_MYSQL_PASSWORD=local-secret',
    )
    _write_repo_env(
        tmp_path,
        'integration',
        '.env.integration.example',
        'DI_EFFECT_IT_MYSQL_HOST=mysql',
        'DI_EFFECT_IT_MYSQL_PORT=3306',
        'DI_EFFECT_IT_MYSQL_DATABASE=warehouse',
        'DI_EFFECT_IT_MYSQL_USER=reader',
        'DI_EFFECT_IT_MYSQL_PASSWORD=secret',
    )

    mapping = build_template_vars(str(tmp_path), 'python')

    assert mapping['DI_EFFECT_IT_MYSQL_CONNECTION_STRING'] == 'mysql:3306/warehouse'
    assert mapping['DI_EFFECT_IT_MYSQL_USER'] == 'reader'
    assert mapping['DI_EFFECT_IT_MYSQL_PASSWORD'] == 'secret'


def test_load_repo_example_template_env_values_ignores_local_and_process_overrides(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('DATABASE_URL', 'postgresql://process/override')
    _write_tools_env(tmp_path, '.env.tools.local', 'DATABASE_URL=postgresql://local/override')
    _write_tools_env(tmp_path, '.env.tools.example', 'DATABASE_URL=sqlite:///tracked-example.db')

    mapping = load_repo_example_template_env_values(tmp_path)

    assert mapping['DATABASE_URL'] == 'sqlite:///tracked-example.db'


def test_load_repo_example_template_env_values_ignores_invalid_example_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_tools_env(tmp_path, '.env.tools.example', 'DATABASE_URL=sqlite:///tracked-example.db')

    def _raise_config_error(_path: Path) -> dict[str, str]:
        raise ConfigError('Failed to parse .env file', path=str(_path))

    monkeypatch.setattr(env_module, 'load_env_file', _raise_config_error)

    assert load_repo_example_template_env_values(tmp_path) == {}


@pytest.mark.parametrize(
    ('existing', 'overlay', 'message'),
    [
        ({}, {}, 'must define object field "mcpServers"'),
        (
            {'mcpServers': []},
            {'mcpServers': {'x': {'command': 'python'}}},
            'Existing MCP config field "mcpServers" must be an object',
        ),
        ({}, {'mcpServers': {1: {'command': 'python'}}}, 'server names must be non-empty strings'),
    ],
)
def test_merge_mcp_config_rejects_invalid_payloads(
    existing: dict[str, object],
    overlay: dict[str, object],
    message: str,
) -> None:
    with pytest.raises(TypeError, match=message):
        merge_mcp_config(existing, overlay, overwrite=True)
