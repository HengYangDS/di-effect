"""MCP payload documents.

Responsibility: read, write, and merge MCP JSON payload documents.
Usage: import from MCP install, doctor, render, and assembly flows.
Boundary: JSON payload/file handling only; no template rendering or host normalization.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Union
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.io.text import read_text_optional

# ============================================================================
# Public API
# ============================================================================


def read_json(path: Union[str, Path]) -> Optional[Dict[str, object]]:
    """Read JSON from a file path or return None if empty or missing."""
    file_path = Path(path)
    raw = read_text_optional(file_path, encoding='utf-8', default='')
    if not raw.strip():
        return None
    return parse_json_mapping(raw)


def write_json(path: Union[str, Path], payload: object) -> None:
    """Write JSON payload to a file path."""
    if not isinstance(payload, Mapping):
        raise TypeError('MCP config must be a JSON object.')
    write_json_mapping(
        path,
        cast(Mapping[str, object], payload),
        indent=2,
        ensure_ascii=True,
        sort_keys=False,
        ensure_parent=True,
    )


def require_mcp_servers_map(payload: Dict[str, object], *, source: str) -> Dict[str, object]:
    """Return the ``mcpServers`` mapping from one MCP payload."""
    if 'mcpServers' not in payload:
        raise ValueError(f'Missing "mcpServers" object in {source}.')
    servers = payload['mcpServers']
    if not isinstance(servers, dict):
        raise TypeError(f'Expected "mcpServers" object in {source}.')
    return cast(Dict[str, object], servers)


def merge_mcp_config(
    existing: Optional[Dict[str, object]],
    overlay: Dict[str, object],
    *,
    overwrite: bool = True,
) -> Dict[str, object]:
    """Merge MCP server definitions into a config payload."""
    if existing is None:
        existing_payload: Dict[str, object] = {}
    elif not isinstance(existing, dict):
        raise TypeError('Existing MCP config must be a JSON object.')
    else:
        existing_payload = existing
    if 'mcpServers' in existing_payload:
        servers = existing_payload['mcpServers']
        if not isinstance(servers, dict):
            raise TypeError('Existing MCP config field "mcpServers" must be an object.')
        server_payloads = cast(Dict[str, object], servers)
    else:
        server_payloads = {}
        existing_payload['mcpServers'] = server_payloads
    if 'mcpServers' not in overlay:
        raise TypeError('MCP overlay must define object field "mcpServers".')
    overlay_servers = overlay['mcpServers']
    if not isinstance(overlay_servers, dict):
        raise TypeError('MCP overlay field "mcpServers" must be an object.')
    overlay_payloads = cast(Dict[str, object], overlay_servers)
    for raw_name, config in overlay_payloads.items():
        if not isinstance(raw_name, str) or not raw_name.strip():
            raise TypeError('MCP overlay server names must be non-empty strings.')
        name = raw_name.strip()
        if not overwrite and name in server_payloads:
            continue
        server_payloads[name] = config
    return existing_payload
