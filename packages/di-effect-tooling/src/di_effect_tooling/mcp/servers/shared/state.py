"""MCP server runtime state persistence.

Responsibility: persist server heartbeat and event records under the control-plane runtime.
Usage: checkout owners record server startup and drift events through this module.
Boundary: state persistence only; checkout comparison logic lives in ``shared.checkout``.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_mapping
from di_effect_stdlib.runtime.time import utc_now_iso
from di_effect_tooling.repo.control_plane.paths import resolve_control_plane_runtime_dir
from di_effect_tooling.repo.runtime.artifacts.writing.jsonl import append_jsonl_mapping_path
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.process.snapshot import resolve_process_start_marker

# ============================================================================
# Public API
# ============================================================================


def append_mcp_tool_invocation_event(
    root: Path,
    *,
    server_name: str,
    tool: str,
    ok: bool,
    payload: Optional[Mapping[str, object]] = None,
) -> None:
    """Append one service-evidence event for an MCP tool invocation."""
    envelope: Dict[str, object] = {
        'event': 'mcp_tool_invocation',
        'timestamp_utc': utc_now_iso(),
        'server': server_name,
        'tool': tool,
        'ok': bool(ok),
    }
    if payload:
        payload_mapping = cast(Mapping[object, object], payload)
        for key, value in payload_mapping.items():
            envelope[str(key)] = value
        envelope.update(
            event='mcp_tool_invocation',
            timestamp_utc=str(envelope.get('timestamp_utc') or '').strip() or utc_now_iso(),
            server=server_name,
            tool=tool,
            ok=bool(ok),
        )
    try:
        append_jsonl_mapping_path(
            Path(root).resolve() / 'var' / 'tools' / 'mcp' / 'events.jsonl',
            envelope,
            ensure_parent=True,
        )
    except OSError:
        return


def mcp_server_runtime_dir(root: Path) -> Path:
    """Return the neutral runtime state directory for MCP server processes."""
    return resolve_control_plane_runtime_dir(Path(root), current_root=Path(root)) / 'mcp_servers'


def record_mcp_server_runtime_state(
    root: Path,
    *,
    server_name: str,
    event: str,
    boot_checkout: Mapping[str, object],
    current_checkout: Optional[Mapping[str, object]] = None,
    status: str = 'active',
    message: str = '',
) -> None:
    """Persist one generic MCP server runtime heartbeat/event record."""
    root_path = Path(root).resolve()
    server = _safe_runtime_name(server_name)
    boot = dict(boot_checkout)
    pid = os.getpid()
    if server and not str(boot.get('server_name') or '').strip():
        boot['server_name'] = server_name
    current = dict(current_checkout) if isinstance(current_checkout, Mapping) else dict(boot)
    payload = {
        'schema_version': 1,
        'kind': 'di-effect.mcp-server-runtime',
        'server_name': server_name,
        'pid': pid,
        'process_start_marker': str(resolve_process_start_marker(pid) or '').strip(),
        'status': status,
        'event': event,
        'message': message,
        'updated_at_utc': utc_now_iso(),
        'repo_root': root_path.as_posix(),
        'boot': boot,
        'current': current,
    }
    runtime_dir = mcp_server_runtime_dir(root_path)
    state_path = runtime_dir / f'{server}.json'
    events_path = runtime_dir / 'events.jsonl'
    try:
        write_text_path(
            state_path,
            dump_json_mapping(payload, indent=2) + '\n',
            encoding='utf-8',
            ensure_parent=True,
            newline='\n',
        )
        append_jsonl_mapping_path(events_path, payload, ensure_parent=True)
    except OSError:
        return


# ============================================================================
# Private Helpers
# ============================================================================


def _safe_runtime_name(value: str) -> str:
    token = ''.join(
        char if char.isalnum() or char in ('-', '_', '.') else '-'
        for char in str(value or '').strip()
    ).strip('-_.')
    return token or 'mcp-server'
