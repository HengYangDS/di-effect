"""MCP template environment resolution helpers.

Responsibility: Resolve MCP template variables from repo and process environment inputs.
Usage: Imported by ``di_effect_tooling.mcp.runtime.configuration.payload`` during template rendering.
Boundary: Environment/path normalization only; no JSON IO or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_tooling.mcp.runtime.templating.template_contract import MCP_TEMPLATE_DIRECT_ENV_KEYS
from di_effect_tooling.mcp.runtime.templating.template_contract import (
    MCP_TEMPLATE_REPO_PATH_ENV_KEYS,
)
from di_effect_tooling.repo.paths.strings import normalize_slash_path

# ============================================================================
# Types and Constants
# ============================================================================

WINDOWS_ABSOLUTE_PATH_RE = re.compile(r'^[A-Za-z]:[\\/]')
_MYSQL_ENV_KEYS = {
    'host': 'DI_EFFECT_IT_MYSQL_HOST',
    'port': 'DI_EFFECT_IT_MYSQL_PORT',
    'database': 'DI_EFFECT_IT_MYSQL_DATABASE',
    'user': 'DI_EFFECT_IT_MYSQL_USER',
    'password': 'DI_EFFECT_IT_MYSQL_PASSWORD',
}

# ============================================================================
# Public API
# ============================================================================


def build_repo_template_env_values(
    root: Path,
    repo_env: Dict[str, str],
    *,
    prefer_process_env: bool,
    allow_process_env: bool,
) -> Dict[str, str]:
    """Build env-derived MCP template values from one env mapping."""
    values: Dict[str, str] = {}
    for name in MCP_TEMPLATE_REPO_PATH_ENV_KEYS:
        path_value = resolve_repo_relative_env_path(
            name,
            root=root,
            fallback=repo_env,
            prefer_process_env=prefer_process_env,
            allow_process_env=allow_process_env,
        )
        if path_value is not None:
            values[name] = path_value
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
    return values


def resolve_repo_relative_env_path(
    name: str,
    *,
    root: Path,
    fallback: Optional[Dict[str, str]] = None,
    prefer_process_env: bool = True,
    allow_process_env: bool = True,
) -> Optional[str]:
    """Resolve one repo env path as an absolute normalized path when possible."""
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


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_env_value(
    name: str,
    *,
    fallback: Optional[Dict[str, str]] = None,
    prefer_process_env: bool = True,
    allow_process_env: bool = True,
) -> Optional[str]:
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


def _is_absolute_env_path(value: str) -> bool:
    token = str(value or '').strip()
    if not token:
        return False
    if token.startswith(('\\\\', '//')):
        return True
    return Path(token).is_absolute() or WINDOWS_ABSOLUTE_PATH_RE.match(token) is not None


def _resolve_env_values(
    names: Mapping[str, str],
    *,
    fallback: Dict[str, str],
    prefer_process_env: bool,
    allow_process_env: bool,
) -> Dict[str, str]:
    values: Dict[str, str] = {}
    for key, name in names.items():
        value = _resolve_env_value(
            name,
            fallback=fallback,
            prefer_process_env=prefer_process_env,
            allow_process_env=allow_process_env,
        )
        if value is not None:
            values[key] = value
    return values


def _build_mysql_template_env_values(
    fallback: Dict[str, str],
    *,
    prefer_process_env: bool,
    allow_process_env: bool,
) -> Dict[str, str]:
    values: Dict[str, str] = {}
    fields = _resolve_env_values(
        _MYSQL_ENV_KEYS,
        fallback=fallback,
        prefer_process_env=prefer_process_env,
        allow_process_env=allow_process_env,
    )
    host = fields.get('host')
    port = fields.get('port')
    database = fields.get('database')
    user = fields.get('user')
    password = fields.get('password')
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
    fields: Dict[str, str] = {}
    for segment in value.split(';'):
        token = segment.strip()
        if not token or '=' not in token:
            continue
        key, raw_value = token.split('=', 1)
        fields[key.strip().lower()] = raw_value.strip()
    return fields
