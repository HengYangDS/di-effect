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
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Union

from di_effect_stdlib.io.text import read_text_optional
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.mcp.runtime.paths import build_repo_pythonpath
from di_effect_tooling.mcp.runtime.paths import normalize_pythonpath
from di_effect_tooling.mcp.runtime.paths import normalize_slash_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'merge_mcp_config',
    'merge_mcp_config_file',
    'read_json',
    'render_template',
    'render_template_text',
    'write_json',
]

# ============================================================================
# Public API
# ============================================================================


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
    """
    if existing is None:
        existing = {}
    servers = existing.get('mcpServers')
    if not isinstance(servers, dict):
        servers = {}
    existing['mcpServers'] = servers
    overlay_servers = overlay.get('mcpServers')
    if not isinstance(overlay_servers, dict):
        return existing
    for name, config in overlay_servers.items():
        if not isinstance(name, str):
            continue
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


# ============================================================================
# Private Helpers
# ============================================================================


def _build_template_vars(repo_root: str, mcp_python: str) -> Dict[str, str]:
    """Return the default template substitution mapping.

    Args:
        repo_root (str): Repository root path.
        mcp_python (str): MCP python interpreter path.

    Returns:
        Dict[str, str]: Template substitution mapping.
    """
    root = normalize_slash_path(repo_root)
    pythonpath = build_repo_pythonpath(Path(repo_root))
    pythonpath = normalize_pythonpath(pythonpath)
    skills_dir = os.environ.get('SKILLS_DIR') or str(Path(repo_root) / 'skills')
    memory_db_path = os.environ.get('MEMORY_DB_PATH') or str(
        Path(repo_root) / 'var' / 'tools' / 'mcp' / 'memory' / 'memory.db'
    )
    database_url = os.environ.get('DATABASE_URL') or 'postgresql://localhost:5432/ai_memory'
    redis_url = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'
    return {
        'REPO_ROOT': root,
        'MCP_PYTHON': normalize_slash_path(mcp_python),
        'PATHSEP': os.pathsep,
        'REPO_PYTHONPATH': pythonpath,
        'SKILLS_DIR': normalize_slash_path(skills_dir),
        'MEMORY_DB_PATH': normalize_slash_path(memory_db_path),
        'DATABASE_URL': database_url,
        'REDIS_URL': redis_url,
    }
