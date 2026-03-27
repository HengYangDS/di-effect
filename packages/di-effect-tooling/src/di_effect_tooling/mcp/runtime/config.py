"""MCP config rendering and merge helpers.

Responsibility: Render MCP templates and merge config overlays.
Usage: Use render_template_text/render_template in MCP CLI flows.
Boundary: JSON read/write only; no process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import re
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Union

from di_effect_stdlib.io.text import read_text_optional
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.mcp.runtime.paths import build_repo_pythonpath
from di_effect_tooling.mcp.runtime.paths import normalize_pythonpath
from di_effect_tooling.mcp.runtime.paths import normalize_slash_path
from di_effect_tooling.mcp.runtime.targets import LOCAL_CLIENT_TARGET
from di_effect_tooling.mcp.runtime.targets import apply_mcp_target_payload
from di_effect_tooling.mcp.runtime.template_contract import MCP_TEMPLATE_DIRECT_ENV_KEYS
from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.env import load_env_file
from di_effect_tooling.repo.env import load_repo_env_values

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_repo_example_template_env_values',
    'load_repo_template_env_values',
    'merge_mcp_config',
    'merge_mcp_config_file',
    'read_json',
    'render_template',
    'render_template_text',
    'sanitize_local_client_mcp_payload',
    'sanitize_mcp_payload_for_target',
    'write_json',
]

# ============================================================================
# Public API
# ============================================================================

WINDOWS_ABSOLUTE_PATH_RE = re.compile(r'^[A-Za-z]:[\\/]')


def read_json(path: Union[str, Path]) -> Optional[Dict[str, object]]:
    """Read JSON from a file path or return None if empty or missing.

    Args:
        path (Union[str, Path]): JSON file path.

    Returns:
        Optional[Dict[str, object]]: Parsed JSON payload.

    Raises:
        TypeError: If the JSON payload is not an object.
    """
    file_path = Path(path)
    raw = read_text_optional(file_path, encoding='utf-8-sig', default='')
    if not raw.strip():
        return None
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise TypeError('MCP config must be a JSON object.')
    return payload


def write_json(path: Union[str, Path], payload: object) -> None:
    """Write JSON payload to a file path.

    Args:
        path (Union[str, Path]): JSON file path.
        payload (object): JSON-serializable payload.
    """
    text = json.dumps(payload, indent=2)
    write_text(Path(path), text, ensure_parent=True)


def render_template_text(template: str, repo_root: str, mcp_python: str) -> Dict[str, object]:
    """Render an MCP server config template from text.

    Args:
        template (str): Template content.
        repo_root (str): Repository root path.
        mcp_python (str): MCP python interpreter path.

    Returns:
        Dict[str, object]: Rendered MCP config payload.

    Raises:
        TypeError: If the rendered payload is not a JSON object.
    """
    template = template.lstrip('\ufeff')
    mapping = _build_template_vars(repo_root, mcp_python)
    for key, value in mapping.items():
        template = template.replace('${%s}' % key, value)
    payload = json.loads(template)
    if not isinstance(payload, dict):
        raise TypeError('Rendered MCP config must be a JSON object.')
    return payload


def render_template(path: Union[str, Path], repo_root: str, mcp_python: str) -> Dict[str, object]:
    """Load and interpolate an MCP server config template.

    Args:
        path (Union[str, Path]): Template file path.
        repo_root (str): Repository root path.
        mcp_python (str): MCP python interpreter path.

    Returns:
        Dict[str, object]: Rendered MCP config payload.
    """
    template_path = Path(path)
    template = read_text_optional(template_path, encoding='utf-8-sig', default='')
    return render_template_text(template, repo_root, mcp_python)


def merge_mcp_config(
    existing: Optional[Dict[str, object]],
    overlay: Dict[str, object],
    *,
    overwrite: bool = True,
) -> Dict[str, object]:
    """Merge MCP server definitions into a config payload.

    Args:
        existing (Optional[Dict[str, object]]): Existing MCP config payload.
        overlay (Dict[str, object]): MCP overlay payload.
        overwrite (bool): Whether to overwrite existing server names.

    Returns:
        Dict[str, object]: Merged MCP config payload.

    Raises:
        TypeError: If existing/overlay payloads do not follow the MCP schema.
    """
    if existing is None:
        existing = {}
    elif not isinstance(existing, dict):
        raise TypeError('Existing MCP config must be a JSON object.')
    if 'mcpServers' in existing:
        servers = existing['mcpServers']
        if not isinstance(servers, dict):
            raise TypeError('Existing MCP config field "mcpServers" must be an object.')
    else:
        servers = {}
        existing['mcpServers'] = servers
    if 'mcpServers' not in overlay:
        raise TypeError('MCP overlay must define object field "mcpServers".')
    overlay_servers = overlay['mcpServers']
    if not isinstance(overlay_servers, dict):
        raise TypeError('MCP overlay field "mcpServers" must be an object.')
    for name, config in overlay_servers.items():
        if not isinstance(name, str) or not name.strip():
            raise TypeError('MCP overlay server names must be non-empty strings.')
        if not overwrite and name in servers:
            continue
        servers[name] = config
    return existing


def merge_mcp_config_file(
    target_path: Union[str, Path],
    overlay: Dict[str, object],
    *,
    overwrite: bool = True,
) -> Dict[str, object]:
    """Merge MCP server definitions into a target config file.

    Args:
        target_path (Union[str, Path]): Target config file path.
        overlay (Dict[str, object]): MCP overlay payload.
        overwrite (bool): Whether to overwrite existing server names.

    Returns:
        Dict[str, object]: Merged MCP config payload.
    """
    existing = read_json(target_path)
    merged = merge_mcp_config(existing, overlay, overwrite=overwrite)
    write_json(target_path, merged)
    return merged


def sanitize_local_client_mcp_payload(
    payload: Optional[Dict[str, object]],
) -> Optional[Dict[str, object]]:
    """Return a local-client-safe MCP payload for AI/Junie-style configs.

    Args:
        payload (Optional[Dict[str, object]]): MCP payload to sanitize.

    Returns:
        Optional[Dict[str, object]]: Sanitized payload, or ``None`` when no payload is provided.
    """
    return sanitize_mcp_payload_for_target(payload, target=LOCAL_CLIENT_TARGET)


def sanitize_mcp_payload_for_target(
    payload: Optional[Dict[str, object]],
    *,
    target: Optional[str] = None,
) -> Optional[Dict[str, object]]:
    """Return an MCP payload adapted for one tracked target.

    Args:
        payload (Optional[Dict[str, object]]): MCP payload to adapt.
        target (Optional[str]): Canonical target or alias. Uses the tracked default target when
            omitted.

    Returns:
        Optional[Dict[str, object]]: Adapted payload, or ``None`` when no payload is provided.
    """
    return apply_mcp_target_payload(payload, target=target)


def load_repo_template_env_values(root: Path) -> Dict[str, str]:
    """Load MCP template variables derived from repo env SSOT.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, str]: Template variables resolved from tracked/local repo env files.
    """
    repo_env = load_repo_env_values(root)
    return _build_repo_template_env_values(root, repo_env, prefer_process_env=True)


def load_repo_example_template_env_values(root: Path) -> Dict[str, str]:
    """Load MCP example template values from tracked env SSOT only.

    This intentionally ignores process/local overrides so generated example files never serialize
    machine-local credentials or URLs.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, str]: Template variables resolved from the tracked example env file.
    """
    example_path = (root / TOOLS_ENV_EXAMPLE_REL_PATH).resolve()
    if not example_path.is_file():
        return {}
    try:
        repo_env = load_env_file(example_path)
    except Exception:  # noqa: BLE001 - callers treat missing example values as optional
        return {}
    return _build_repo_template_env_values(root, repo_env, prefer_process_env=False)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_template_vars(repo_root: str, mcp_python: str) -> Dict[str, str]:
    """Return the template substitution mapping.

    Args:
        repo_root (str): Repository root path.
        mcp_python (str): MCP python interpreter path.

    Returns:
        Dict[str, str]: Template substitution mapping.
    """
    root_path = Path(repo_root)
    root = normalize_slash_path(repo_root)
    repo_env = load_repo_env_values(root_path)
    repo_template_env = load_repo_template_env_values(root_path)
    pythonpath = build_repo_pythonpath(root_path)
    pythonpath = normalize_pythonpath(pythonpath)
    skills_dir = _resolve_repo_relative_env_path(
        'SKILLS_DIR',
        root=root_path,
        fallback=repo_env,
    ) or str(root_path / 'skills')
    memory_db_path = _resolve_repo_relative_env_path(
        'MEMORY_DB_PATH',
        root=root_path,
        fallback=repo_env,
    ) or str(root_path / 'var' / 'tools' / 'mcp' / 'memory' / 'memory.db')
    template_vars = {
        'REPO_ROOT': root,
        'MCP_PYTHON': normalize_slash_path(mcp_python),
        'PATHSEP': os.pathsep,
        'REPO_PYTHONPATH': pythonpath,
        'SKILLS_DIR': normalize_slash_path(skills_dir),
        'MEMORY_DB_PATH': normalize_slash_path(memory_db_path),
    }
    template_vars.update(repo_template_env)
    return template_vars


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
        Optional[str]: Normalized env value, or None when unset or blank.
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
        Optional[str]: Normalized absolute path string, or None when unset or blank.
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
