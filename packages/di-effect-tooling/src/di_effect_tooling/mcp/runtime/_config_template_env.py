"""Private MCP template env helpers.

Responsibility: resolve MCP template variables from repo env state and process overrides.
Usage: imported by sibling MCP config helpers only.
Boundary: env/path normalization only; no JSON config merge or CLI behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
from pathlib import Path
from typing import Dict
from typing import Optional

from di_effect_tooling.mcp.runtime.template_contract import MCP_TEMPLATE_DIRECT_ENV_KEYS
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.work_tracking.env_contract import resolve_youtrack_env_config

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

WINDOWS_ABSOLUTE_PATH_RE = re.compile(r'^[A-Za-z]:[\\/]')

# ============================================================================
# Private Helpers
# ============================================================================


def _build_repo_template_env_values(
    root: Path,
    repo_env: Dict[str, str],
    *,
    prefer_process_env: bool,
) -> Dict[str, str]:
    """Build env-derived MCP template values from one env mapping.

    Args:
        root (Path): Repository root.
        repo_env (Dict[str, str]): Env mapping loaded from tracked/local repo env files.
        prefer_process_env (bool): Whether process env values override the mapping.

    Returns:
        Dict[str, str]: Template variables derived from repo env values.
    """
    values: Dict[str, str] = {}
    skills_dir = _resolve_repo_relative_env_path(
        'SKILLS_DIR',
        root=root,
        fallback=repo_env,
        prefer_process_env=prefer_process_env,
    )
    if skills_dir is not None:
        values['SKILLS_DIR'] = skills_dir
    memory_db_path = _resolve_repo_relative_env_path(
        'MEMORY_DB_PATH',
        root=root,
        fallback=repo_env,
        prefer_process_env=prefer_process_env,
    )
    if memory_db_path is not None:
        values['MEMORY_DB_PATH'] = memory_db_path
    for name in MCP_TEMPLATE_DIRECT_ENV_KEYS:
        value = _resolve_env_value(name, fallback=repo_env, prefer_process_env=prefer_process_env)
        if value is not None:
            values[name] = value
    values.update(_build_mysql_template_env_values(repo_env, prefer_process_env=prefer_process_env))
    values.update(_build_mssql_template_env_values(repo_env, prefer_process_env=prefer_process_env))
    duckdb_path = _resolve_repo_relative_env_path(
        'DI_EFFECT_IT_DUCKDB_PATH',
        root=root,
        fallback=repo_env,
        prefer_process_env=prefer_process_env,
    )
    if duckdb_path is not None:
        values['DI_EFFECT_IT_DUCKDB_PATH'] = duckdb_path
    _apply_youtrack_template_env_values(values, repo_env=repo_env)
    return values


def _resolve_env_value(
    name: str,
    *,
    fallback: Optional[Dict[str, str]] = None,
    prefer_process_env: bool = True,
) -> Optional[str]:
    """Return a stripped environment value when set and non-empty.

    Args:
        name (str): Environment variable name.
        fallback (Optional[Dict[str, str]]): Fallback mapping checked after process env.
        prefer_process_env (bool): Whether to consult process env before fallback.

    Returns:
        Optional[str]: Normalized env value, or ``None`` when unset or blank.
    """
    raw = os.environ.get(name) if prefer_process_env else None
    if raw is None and fallback is not None:
        raw = fallback.get(name)
    if raw is None:
        return None
    value = raw.strip()
    if not value:
        return None
    return value


def _resolve_repo_relative_env_path(
    name: str,
    *,
    root: Path,
    fallback: Optional[Dict[str, str]] = None,
    prefer_process_env: bool = True,
) -> Optional[str]:
    """Resolve a repo env path as an absolute normalized path when possible.

    Args:
        name (str): Environment variable name.
        root (Path): Repository root used for relative path resolution.
        fallback (Optional[Dict[str, str]]): Fallback mapping checked after process env.
        prefer_process_env (bool): Whether to consult process env before fallback.

    Returns:
        Optional[str]: Normalized absolute path string, or ``None`` when unset or blank.
    """
    value = _resolve_env_value(name, fallback=fallback, prefer_process_env=prefer_process_env)
    if value is None:
        return None
    path = Path(value).expanduser()
    if not _is_absolute_env_path(value):
        path = (root / path).resolve()
    return normalize_slash_path(str(path))


def _is_absolute_env_path(value: str) -> bool:
    """Return whether one environment path token is absolute on POSIX, Windows, or UNC.

    Args:
        value (str): Raw environment path token to classify.

    Returns:
        bool: True when the token is absolute on POSIX, Windows, or UNC.
    """
    token = str(value or '').strip()
    if not token:
        return False
    if token.startswith(('\\\\', '//')):
        return True
    return Path(token).is_absolute() or WINDOWS_ABSOLUTE_PATH_RE.match(token) is not None


def _apply_youtrack_template_env_values(
    values: Dict[str, str], *, repo_env: Dict[str, str]
) -> None:
    """Apply canonical YouTrack template vars with repo-local values taking precedence.

    Repo-local tools env values should override ambient process values for YouTrack runtime keys
    when present, while unrelated MCP template keys keep their existing process-env precedence.

    Args:
        values (Dict[str, str]): Template env values built so far.
        repo_env (Dict[str, str]): Repo-local env mapping loaded from tracked/local files.
    """
    youtrack_keys = (
        'DI_EFFECT_YOUTRACK_URL',
        'DI_EFFECT_YOUTRACK_TOKEN',
        'DI_EFFECT_YOUTRACK_PROJECT',
        'DI_EFFECT_YOUTRACK_PORT',
        'YOUTRACK_MCP_URL',
        'YOUTRACK_MCP_AUTH_HEADER',
    )
    source: Dict[str, str] = {}
    for key in youtrack_keys:
        if key in values:
            source[key] = str(values[key])
    for key in youtrack_keys:
        if key in repo_env:
            source[key] = str(repo_env[key])
    if not source:
        return
    resolved = resolve_youtrack_env_config(source, merge_source_env=False).to_env()
    for key, value in resolved.items():
        normalized_key = str(key)
        normalized_value = str(value or '')
        if normalized_value or normalized_key in source or normalized_key in values:
            values[normalized_key] = normalized_value


def _build_mysql_template_env_values(
    fallback: Dict[str, str],
    *,
    prefer_process_env: bool,
) -> Dict[str, str]:
    """Return MySQL MCP template vars derived from integration env SSOT.

    Args:
        fallback (Dict[str, str]): Fallback env mapping loaded from repo env files.
        prefer_process_env (bool): Whether process env values override the mapping.

    Returns:
        Dict[str, str]: MySQL-related MCP template variables.
    """
    values: Dict[str, str] = {}
    host = _resolve_env_value(
        'DI_EFFECT_IT_MYSQL_HOST',
        fallback=fallback,
        prefer_process_env=prefer_process_env,
    )
    port = _resolve_env_value(
        'DI_EFFECT_IT_MYSQL_PORT',
        fallback=fallback,
        prefer_process_env=prefer_process_env,
    )
    database = _resolve_env_value(
        'DI_EFFECT_IT_MYSQL_DATABASE',
        fallback=fallback,
        prefer_process_env=prefer_process_env,
    )
    user = _resolve_env_value(
        'DI_EFFECT_IT_MYSQL_USER',
        fallback=fallback,
        prefer_process_env=prefer_process_env,
    )
    password = _resolve_env_value(
        'DI_EFFECT_IT_MYSQL_PASSWORD',
        fallback=fallback,
        prefer_process_env=prefer_process_env,
    )
    if host and port and database:
        values['DI_EFFECT_IT_MYSQL_CONNECTION_STRING'] = f'{host}:{port}/{database}'
    if user is not None:
        values['DI_EFFECT_IT_MYSQL_USER'] = user
    if password is not None:
        values['DI_EFFECT_IT_MYSQL_PASSWORD'] = password
    return values


def _build_mssql_template_env_values(
    fallback: Dict[str, str],
    *,
    prefer_process_env: bool,
) -> Dict[str, str]:
    """Return MSSQL MCP template vars derived from the canonical DSN.

    Args:
        fallback (Dict[str, str]): Fallback env mapping loaded from repo env files.
        prefer_process_env (bool): Whether process env values override the mapping.

    Returns:
        Dict[str, str]: MSSQL-related MCP template variables.
    """
    dsn = _resolve_env_value(
        'DI_EFFECT_IT_MSSQL_DSN',
        fallback=fallback,
        prefer_process_env=prefer_process_env,
    )
    if dsn is None:
        return {}
    fields = _parse_semicolon_mapping(dsn)
    values: Dict[str, str] = {}
    server_name = fields.get('server')
    database_name = fields.get('database')
    username = fields.get('uid') or fields.get('user id')
    password = fields.get('pwd') or fields.get('password')
    if server_name:
        values['DI_EFFECT_IT_MSSQL_SERVER_NAME'] = server_name
    if database_name:
        values['DI_EFFECT_IT_MSSQL_DATABASE_NAME'] = database_name
    if username:
        values['DI_EFFECT_IT_MSSQL_SQL_AUTH_MODE'] = 'sql'
        values['DI_EFFECT_IT_MSSQL_USERNAME'] = username
    if password:
        values['DI_EFFECT_IT_MSSQL_PASSWORD'] = password
    return values


def _parse_semicolon_mapping(value: str) -> Dict[str, str]:
    """Parse ``key=value`` segments separated by semicolons into one mapping.

    Args:
        value (str): Raw semicolon-delimited mapping string.

    Returns:
        Dict[str, str]: Parsed lowercase key/value mapping.
    """
    fields: Dict[str, str] = {}
    for segment in value.split(';'):
        token = segment.strip()
        if not token or '=' not in token:
            continue
        key, raw_value = token.split('=', 1)
        fields[key.strip().lower()] = raw_value.strip()
    return fields
