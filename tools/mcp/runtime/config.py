"""Config helpers for MCP tooling."""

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

from .paths import _build_repo_pythonpath
from .paths import _normalize_pythonpath
from .paths import _normalize_slash_path

# ============================================================================
# Helpers
# ============================================================================


def _read_json(path: Union[str, Path]) -> Optional[object]:
    """Read JSON from a file path or return None if empty or missing."""
    file_path = Path(path)
    raw = read_text_optional(file_path, encoding='utf-8-sig', default='')
    if not raw.strip():
        return None
    return json.loads(raw)


def _write_json(path: Union[str, Path], payload: object) -> None:
    """Write JSON payload to a file path."""
    text = json.dumps(payload, indent=2)
    write_text(Path(path), text, ensure_parent=True)


def _render_template(path: Union[str, Path], repo_root: str, mcp_python: str) -> Dict[str, object]:
    """Load and interpolate an MCP server config template."""
    template_path = Path(path)
    template = read_text_optional(template_path, encoding='utf-8', default='')
    mapping = _build_template_vars(repo_root, mcp_python)
    for key, value in mapping.items():
        template = template.replace('${%s}' % key, value)
    return json.loads(template)


def _merge_mcp_config(
    existing: Optional[Dict[str, object]],
    overlay: Dict[str, object],
    *,
    overwrite: bool = True,
) -> Dict[str, object]:
    """Merge MCP server definitions into a config payload."""
    if existing is None:
        existing = {}
    if 'mcpServers' not in existing or not isinstance(existing['mcpServers'], dict):
        existing['mcpServers'] = {}
    for name, config in overlay.get('mcpServers', {}).items():
        if not overwrite and name in existing['mcpServers']:
            continue
        existing['mcpServers'][name] = config
    return existing


def _merge_mcp_config_file(
    target_path: Union[str, Path],
    overlay: Dict[str, object],
    *,
    overwrite: bool = True,
) -> Dict[str, object]:
    """Merge MCP server definitions into a target config file."""
    existing = _read_json(target_path)
    merged = _merge_mcp_config(existing, overlay, overwrite=overwrite)
    _write_json(target_path, merged)
    return merged


def _build_template_vars(repo_root: str, mcp_python: str) -> Dict[str, str]:
    """Return the default template substitution mapping."""
    root = _normalize_slash_path(repo_root)
    pythonpath = _build_repo_pythonpath(Path(repo_root))
    pythonpath = _normalize_pythonpath(pythonpath)
    return {
        'REPO_ROOT': root,
        'MCP_PYTHON': _normalize_slash_path(mcp_python),
        'PATHSEP': os.pathsep,
        'REPO_PYTHONPATH': pythonpath,
    }
