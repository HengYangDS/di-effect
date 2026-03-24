"""MCP template env contract and placeholder helpers.

Responsibility: Keep MCP template env rules, sample values, and validators in one place.
Usage: Import from runtime config, CLI checks, and example sync scripts.
Boundary: Pure helpers only; no filesystem writes or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple
from typing import cast

from di_effect_tooling.mcp.runtime.paths import normalize_slash_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MCP_TEMPLATE_DERIVED_KEYS',
    'MCP_TEMPLATE_DIRECT_ENV_KEYS',
    'MCP_TEMPLATE_EXAMPLE_SAMPLE_VALUES',
    'MCP_TEMPLATE_PLACEHOLDER_PATTERN',
    'MCP_TEMPLATE_REPO_PATH_ENV_KEYS',
    'MCP_TEMPLATE_SSOT_EXEMPT_KEYS',
    'MCP_TEMPLATE_STRICT_RENDER_KEYS',
    'collect_memory_db_path_hygiene_issues',
    'collect_unresolved_template_vars',
]

# ============================================================================
# Types and Constants
# ============================================================================

MCP_TEMPLATE_PLACEHOLDER_PATTERN = re.compile(r'\$\{([A-Za-z_][A-Za-z0-9_]*)\}')
MCP_TEMPLATE_STRUCTURAL_KEYS = frozenset(('REPO_ROOT', 'MCP_PYTHON', 'PATHSEP', 'REPO_PYTHONPATH'))
MCP_TEMPLATE_REPO_PATH_ENV_KEYS = (
    'SKILLS_DIR',
    'MEMORY_DB_PATH',
    'DI_EFFECT_IT_DUCKDB_PATH',
)
MCP_TEMPLATE_DIRECT_ENV_KEYS = (
    'DATABASE_URL',
    'REDIS_URL',
    'CONTEXT7_API_KEY',
    'GITHUB_PERSONAL_ACCESS_TOKEN',
    'YOUTRACK_MCP_URL',
    'YOUTRACK_MCP_AUTH_HEADER',
    'MOTHERDUCK_TOKEN',
)
MCP_TEMPLATE_DERIVED_KEYS = frozenset(
    (
        'DI_EFFECT_IT_MYSQL_CONNECTION_STRING',
        'DI_EFFECT_IT_MYSQL_USER',
        'DI_EFFECT_IT_MYSQL_PASSWORD',
        'DI_EFFECT_IT_MSSQL_SERVER_NAME',
        'DI_EFFECT_IT_MSSQL_DATABASE_NAME',
        'DI_EFFECT_IT_MSSQL_SQL_AUTH_MODE',
        'DI_EFFECT_IT_MSSQL_USERNAME',
        'DI_EFFECT_IT_MSSQL_PASSWORD',
    )
)
MCP_TEMPLATE_SSOT_EXEMPT_KEYS = frozenset(
    (*MCP_TEMPLATE_STRUCTURAL_KEYS, *MCP_TEMPLATE_DERIVED_KEYS)
)
MCP_TEMPLATE_STRICT_RENDER_KEYS = frozenset(
    (
        *MCP_TEMPLATE_STRUCTURAL_KEYS,
        'SKILLS_DIR',
        'MEMORY_DB_PATH',
        'DATABASE_URL',
        'REDIS_URL',
        'YOUTRACK_MCP_URL',
        'YOUTRACK_MCP_AUTH_HEADER',
        *MCP_TEMPLATE_DERIVED_KEYS,
        'DI_EFFECT_IT_DUCKDB_PATH',
    )
)
MCP_TEMPLATE_EXAMPLE_SAMPLE_VALUES = {
    'REPO_ROOT': '<REPO_ROOT>',
    'MCP_PYTHON': '<MCP_PYTHON_EXECUTABLE>',
    'PATHSEP': ';',
    'REPO_PYTHONPATH': '<REPO_PYTHONPATH>',
    'SKILLS_DIR': '<REPO_ROOT>/skills',
    'MEMORY_DB_PATH': '<REPO_ROOT>/var/tools/mcp/memory/memory.db',
    'DATABASE_URL': 'sqlite:///var/tools/mcp/memory/memory.db',
    'REDIS_URL': 'redis://127.0.0.1:6379/0',
    'CONTEXT7_API_KEY': 'replace_with_context7_api_key',
    'GITHUB_PERSONAL_ACCESS_TOKEN': 'replace_with_github_pat',
    'YOUTRACK_MCP_URL': 'http://localhost:8081/mcp',
    'YOUTRACK_MCP_AUTH_HEADER': 'Bearer replace_with_youtrack_token',
    'DI_EFFECT_IT_MYSQL_CONNECTION_STRING': 'mysql:3306/app_db',
    'DI_EFFECT_IT_MYSQL_USER': 'user',
    'DI_EFFECT_IT_MYSQL_PASSWORD': '__SET_ME__',
    'DI_EFFECT_IT_MSSQL_SERVER_NAME': 'mssql,1433',
    'DI_EFFECT_IT_MSSQL_DATABASE_NAME': 'db',
    'DI_EFFECT_IT_MSSQL_SQL_AUTH_MODE': 'sql',
    'DI_EFFECT_IT_MSSQL_USERNAME': 'user',
    'DI_EFFECT_IT_MSSQL_PASSWORD': '__SET_ME__',
    'DI_EFFECT_IT_DUCKDB_PATH': '<REPO_ROOT>/var/data/duckdb/warehouse.duckdb',
    'MOTHERDUCK_TOKEN': 'replace_with_motherduck_token',
}

# ============================================================================
# Public API
# ============================================================================


def collect_unresolved_template_vars(
    payload: object,
    *,
    path: str = '$',
) -> List[Tuple[str, str]]:
    """Collect unresolved ``${...}`` placeholders from one nested payload.

    Args:
        payload (object): Nested payload to scan for placeholders.
        path (str): JSON-path prefix for location tracking.

    Returns:
        List[Tuple[str, str]]: Pairs of (path, variable_name) for unresolved placeholders.
    """
    if isinstance(payload, dict):
        unresolved: List[Tuple[str, str]] = []
        for key, value in payload.items():
            unresolved.extend(collect_unresolved_template_vars(value, path=f'{path}.{key}'))
        return unresolved
    if isinstance(payload, list):
        unresolved_items: List[Tuple[str, str]] = []
        for index, value in enumerate(payload):
            unresolved_items.extend(
                collect_unresolved_template_vars(value, path=f'{path}[{index}]')
            )
        return unresolved_items
    if isinstance(payload, str):
        names = sorted(set(MCP_TEMPLATE_PLACEHOLDER_PATTERN.findall(payload)))
        return [(path, name) for name in names]
    return []


def collect_memory_db_path_hygiene_issues(
    payload: Dict[str, object],
    *,
    root: Path,
) -> List[str]:
    """Collect memory-local DB path hygiene issues for repo-local paths.

    Args:
        payload (Dict[str, object]): Rendered MCP config payload.
        root (Path): Repository root path.

    Returns:
        List[str]: List of hygiene issue descriptions.
    """
    servers = payload.get('mcpServers')
    if not isinstance(servers, dict):
        return ['Rendered MCP config must define object field "mcpServers".']
    servers_payload = cast(Dict[str, object], servers)
    memory_local = servers_payload.get('memory-local')
    if memory_local is None:
        return []
    if not isinstance(memory_local, dict):
        return ['mcpServers.memory-local must be an object.']
    memory_local_payload = cast(Dict[str, object], memory_local)
    env = memory_local_payload.get('env')
    if not isinstance(env, dict):
        return ['mcpServers.memory-local.env must be an object.']
    env_payload = cast(Dict[str, object], env)

    raw_path = env_payload.get('MEMORY_DB_PATH')
    if not isinstance(raw_path, str) or not raw_path.strip():
        return ['mcpServers.memory-local.env.MEMORY_DB_PATH must be a non-empty string.']
    if MCP_TEMPLATE_PLACEHOLDER_PATTERN.search(raw_path):
        return ['mcpServers.memory-local.env.MEMORY_DB_PATH must not contain unresolved ${...}.']

    normalized_path = normalize_slash_path(raw_path)
    root_path = normalize_slash_path(str(root))
    repo_prefix = root_path + '/'
    safe_prefix = root_path + '/var/tools/mcp/memory/'
    if normalized_path.startswith(repo_prefix) and not normalized_path.startswith(safe_prefix):
        return [
            'mcpServers.memory-local.env.MEMORY_DB_PATH must live under '
            'var/tools/mcp/memory/ when pointing inside repo root.'
        ]
    return []
