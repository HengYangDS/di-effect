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
# Private Helpers
# ============================================================================

WINDOWS_ABSOLUTE_PATH_RE = re.compile(r'^[A-Za-z]:[\\/]')


def _build_repo_template_env_values(
    root: Path,
    repo_env: Dict[str, str],
    *,
    prefer_process_env: bool,
    allow_process_env: bool,
) -> Dict[str, str]:
    """Build env-derived MCP template values from one env mapping.

    Args:
        root (Path): Repository root used to resolve repo-relative paths.
        repo_env (Dict[str, str]): Repo-local environment mapping.
        prefer_process_env (bool): Whether process env should override repo-local env first.
        allow_process_env (bool): Whether process env may participate in resolution.

    Returns:
        Dict[str, str]: Template environment values for MCP config rendering.
    """
    values: Dict[str, str] = {}
    skills_dir = _resolve_repo_relative_env_path(
        'SKILLS_DIR',
        root=root,
        fallback=repo_env,
        prefer_process_env=prefer_process_env,
        allow_process_env=allow_process_env,
    )
    if skills_dir is not None:
        values['SKILLS_DIR'] = skills_dir
    memory_db_path = _resolve_repo_relative_env_path(
        'MEMORY_DB_PATH',
        root=root,
        fallback=repo_env,
        prefer_process_env=prefer_process_env,
        allow_process_env=allow_process_env,
    )
    if memory_db_path is not None:
        values['MEMORY_DB_PATH'] = memory_db_path
    for name in MCP_TEMPLATE_DIRECT_ENV_KEYS:
        value = _resolve_env_value(
            name,
            fallback=repo_env,
            prefer_process_env=prefer_process_env,
            allow_process_env=allow_process_env,
        )
        if value is not None:
            values[name] = value
    values.update(
        _build_mysql_template_env_values(
            repo_env,
            prefer_process_env=prefer_process_env,
            allow_process_env=allow_process_env,
        )
    )
    values.update(
        _build_mssql_template_env_values(
            repo_env,
            prefer_process_env=prefer_process_env,
            allow_process_env=allow_process_env,
        )
    )
    duckdb_path = _resolve_repo_relative_env_path(
        'DI_EFFECT_IT_DUCKDB_PATH',
        root=root,
        fallback=repo_env,
        prefer_process_env=prefer_process_env,
        allow_process_env=allow_process_env,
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
    allow_process_env: bool = True,
) -> Optional[str]:
    """Return a stripped environment value when set and non-empty.

    Args:
        name (str): Environment variable name to resolve.
        fallback (Optional[Dict[str, str]]): Optional fallback mapping when process env is unset.
        prefer_process_env (bool): Whether process env should be checked before fallback.
        allow_process_env (bool): Whether process env may be consulted at all.

    Returns:
        Optional[str]: Normalized non-empty environment value when present.
    """
    raw = None
    if allow_process_env and prefer_process_env:
        raw = os.environ.get(name)
    if raw is None and fallback is not None:
        raw = fallback.get(name)
    if raw is None and allow_process_env and not prefer_process_env:
        raw = os.environ.get(name)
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
    allow_process_env: bool = True,
) -> Optional[str]:
    """Resolve a repo env path as an absolute normalized path when possible.

    Args:
        name (str): Environment variable name that stores the path token.
        root (Path): Repository root used to resolve relative paths.
        fallback (Optional[Dict[str, str]]): Optional fallback mapping when process env is unset.
        prefer_process_env (bool): Whether process env should be checked before fallback.
        allow_process_env (bool): Whether process env may be consulted at all.

    Returns:
        Optional[str]: Absolute normalized path when the env value is present.
    """
    value = _resolve_env_value(
        name,
        fallback=fallback,
        prefer_process_env=prefer_process_env,
        allow_process_env=allow_process_env,
    )
    if value is None:
        return None
    path = Path(value).expanduser()
    if not _is_absolute_env_path(value):
        path = (root / path).resolve()
    return normalize_slash_path(str(path))


def _is_absolute_env_path(value: str) -> bool:
    """Return whether one environment path token is absolute on POSIX, Windows, or UNC.

    Args:
        value (str): Environment path token to inspect.

    Returns:
        bool: True when the path token is absolute on a supported platform.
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
    """Apply canonical YouTrack template vars without introducing empty synthetic keys."""
    resolved = resolve_youtrack_env_config(
        values,
        source_env=repo_env,
        merge_source_env=False,
    ).to_env()
    for key, value in resolved.items():
        normalized_key = str(key)
        normalized_value = str(value or '')
        if normalized_value or normalized_key in values:
            values[normalized_key] = normalized_value


def _build_mysql_template_env_values(
    fallback: Dict[str, str],
    *,
    prefer_process_env: bool,
    allow_process_env: bool,
) -> Dict[str, str]:
    """Return MySQL MCP template vars derived from integration env SSOT.

    Args:
        fallback (Dict[str, str]): Repo-local fallback environment mapping.
        prefer_process_env (bool): Whether process env should override fallback values first.
        allow_process_env (bool): Whether process env may participate in resolution.

    Returns:
        Dict[str, str]: MySQL template environment values derived from integration settings.
    """
    values: Dict[str, str] = {}
    host = _resolve_env_value(
        'DI_EFFECT_IT_MYSQL_HOST',
        fallback=fallback,
        prefer_process_env=prefer_process_env,
        allow_process_env=allow_process_env,
    )
    port = _resolve_env_value(
        'DI_EFFECT_IT_MYSQL_PORT',
        fallback=fallback,
        prefer_process_env=prefer_process_env,
        allow_process_env=allow_process_env,
    )
    database = _resolve_env_value(
        'DI_EFFECT_IT_MYSQL_DATABASE',
        fallback=fallback,
        prefer_process_env=prefer_process_env,
        allow_process_env=allow_process_env,
    )
    user = _resolve_env_value(
        'DI_EFFECT_IT_MYSQL_USER',
        fallback=fallback,
        prefer_process_env=prefer_process_env,
        allow_process_env=allow_process_env,
    )
    password = _resolve_env_value(
        'DI_EFFECT_IT_MYSQL_PASSWORD',
        fallback=fallback,
        prefer_process_env=prefer_process_env,
        allow_process_env=allow_process_env,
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
    allow_process_env: bool,
) -> Dict[str, str]:
    """Return MSSQL MCP template vars derived from the canonical DSN.

    Args:
        fallback (Dict[str, str]): Repo-local fallback environment mapping.
        prefer_process_env (bool): Whether process env should override fallback values first.
        allow_process_env (bool): Whether process env may participate in resolution.

    Returns:
        Dict[str, str]: MSSQL template environment values derived from the canonical DSN.
    """
    dsn = _resolve_env_value(
        'DI_EFFECT_IT_MSSQL_DSN',
        fallback=fallback,
        prefer_process_env=prefer_process_env,
        allow_process_env=allow_process_env,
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
        value (str): Semicolon-separated ``key=value`` segments.

    Returns:
        Dict[str, str]: Lower-cased mapping parsed from the semicolon-delimited input.
    """
    fields: Dict[str, str] = {}
    for segment in value.split(';'):
        token = segment.strip()
        if not token or '=' not in token:
            continue
        key, raw_value = token.split('=', 1)
        fields[key.strip().lower()] = raw_value.strip()
    return fields
