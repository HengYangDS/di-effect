"""Control-plane agent presence helpers.

Responsibility: read and write control-plane agent heartbeat metadata.
Usage: call write_agent_heartbeat() during pulse and load_agent_heartbeats() for board rendering.
Boundary: only touches heartbeat files; semantic payload shaping lives in repo.control_plane owners.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import socket
from datetime import datetime
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional

from di_effect_cli.control_plane.core.time import now_ts
from di_effect_cli.control_plane.core.worktree import current_checkout_metadata
from di_effect_cli.control_plane.core.worktree import require_checkout_single_writer
from di_effect_cli.control_plane.io.json import read_json
from di_effect_cli.control_plane.io.json import write_json
from di_effect_cli.control_plane.io.paths import resolve_runtime_paths
from di_effect_cli.control_plane.state.runtime.directives import sync_active_directive
from di_effect_stdlib.runtime.time import utc_datetime
from di_effect_stdlib.runtime.time import utc_now_token
from di_effect_tooling.repo.control_plane.presence import apply_presence_progress_metadata
from di_effect_tooling.repo.control_plane.presence import build_agent_presence_payload
from di_effect_tooling.repo.control_plane.presence import build_agent_presence_runtime_payload
from di_effect_tooling.repo.control_plane.presence import build_presence_control_plane_env_payload
from di_effect_tooling.repo.control_plane.presence import build_pulse_presence_payload
from di_effect_tooling.repo.control_plane.presence import project_file_presence_payload
from di_effect_tooling.repo.control_plane.runtime.coordination import list_active_pulses
from di_effect_tooling.repo.control_plane.runtime.coordination import prune_stale_pulses

# ============================================================================
# Types and Constants
# ============================================================================

_PRESENCE_DIR_NAME = 'presence'
_PRESENCE_ARCHIVE_DIR_NAME = 'archive'
_PRESENCE_RETIRE_AFTER_SECONDS = 7 * 24 * 60 * 60

# ============================================================================
# Public API
# ============================================================================


def write_agent_heartbeat(
    agent_id: str,
    *,
    paths: Optional[object] = None,
    updates: Optional[Mapping[str, object]] = None,
    enforce_single_writer: bool = True,
) -> None:
    """Write a control-plane heartbeat file for the agent."""
    resolved_paths = resolve_runtime_paths(paths)
    if enforce_single_writer:
        require_checkout_single_writer(
            getattr(resolved_paths, 'root', None) or getattr(resolved_paths, 'checkout_root', None),
            current_agent_id=agent_id,
        )
    presence_dir = resolved_paths.base_dir / _PRESENCE_DIR_NAME
    presence_dir.mkdir(parents=True, exist_ok=True)
    path = presence_dir / f'{_safe_agent_filename(agent_id)}.json'
    existing = read_json(path) or {}
    checkout_root = getattr(resolved_paths, 'root', None) or getattr(
        resolved_paths, 'checkout_root', None
    )
    directive = (
        sync_active_directive(paths=resolved_paths, current_agent_id=agent_id)
        if enforce_single_writer
        else sync_active_directive(paths=resolved_paths, enforce_single_writer=False)
    )
    payload = build_agent_presence_payload(
        agent_id,
        runtime=build_agent_presence_runtime_payload(
            ts=now_ts(),
            pid=os.getpid(),
            host=socket.gethostname(),
            directive=directive,
            checkout_metadata=current_checkout_metadata(),
            control_plane_facts=build_presence_control_plane_env_payload(
                checkout_root,
                env=os.environ,
            ),
            provider=os.environ.get('AGENT_PROVIDER'),
            model=os.environ.get('AGENT_MODEL'),
            capabilities=os.environ.get('AGENT_CAPABILITIES'),
        ),
        existing=existing,
        updates=dict(updates or {}),
    )
    write_json(path, payload)


def load_agent_heartbeats(*, paths: Optional[object] = None) -> List[Dict[str, Any]]:
    """Load heartbeat metadata from file-backed presence and standardized pulses."""
    runtime_paths = resolve_runtime_paths(paths)
    prune_stale_pulses(root=runtime_paths.root)
    presence_dir = runtime_paths.base_dir / _PRESENCE_DIR_NAME
    now = utc_datetime()
    heartbeats: List[Dict[str, Any]] = []

    if presence_dir.exists():
        for path in sorted(presence_dir.glob('*.json')):
            heartbeat = _live_presence_payload(path, now=now)
            if heartbeat is not None:
                heartbeats.append(heartbeat)

    for pulse in list_active_pulses(root=runtime_paths.root):
        existing = next((item for item in heartbeats if item['agent_id'] == pulse.agent_id), None)
        payload = build_pulse_presence_payload(pulse, now=now)
        if existing is not None:
            existing.update(payload)
            apply_presence_progress_metadata(existing, now=now)
            continue
        heartbeats.append(payload)

    heartbeats.sort(key=lambda item: item.get('agent_id') or '')
    return heartbeats


# ============================================================================
# Private Helpers
# ============================================================================


def _live_presence_payload(path: Path, *, now: datetime) -> Optional[Dict[str, Any]]:
    payload = project_file_presence_payload(
        read_json(path) or {},
        path=path,
        now=now,
    )
    if _presence_retired(payload, presence_path=path, now=now):
        _archive_presence_file(path)
        return None
    return payload


def _presence_retired(
    payload: Mapping[str, Any],
    *,
    presence_path: Path,
    now: datetime,
) -> bool:
    age_seconds = _presence_age_seconds(payload, presence_path=presence_path, now=now)
    return age_seconds is not None and age_seconds > _PRESENCE_RETIRE_AFTER_SECONDS


def _presence_age_seconds(
    payload: Mapping[str, Any],
    *,
    presence_path: Path,
    now: datetime,
) -> Optional[int]:
    payload_age = payload.get('age_seconds')
    if isinstance(payload_age, int) and not isinstance(payload_age, bool):
        return max(0, payload_age)
    try:
        return max(0, int(now.timestamp() - presence_path.stat().st_mtime))
    except OSError:
        return None


def _archive_presence_file(path: Path) -> None:
    archive_dir = path.parent / _PRESENCE_ARCHIVE_DIR_NAME
    archive_dir.mkdir(parents=True, exist_ok=True)
    target = archive_dir / path.name
    if target.exists():
        target = archive_dir / '{}.{}.json'.format(
            path.stem,
            utc_now_token(separator='T', suffix='Z'),
        )
    try:
        path.replace(target)
    except OSError:
        return


def _safe_agent_filename(agent_id: str) -> str:
    """Return a filesystem-safe file stem for one agent id."""
    if not agent_id:
        return 'agent'
    safe = []
    for char in agent_id:
        if char.isalnum() or char in ('-', '_', '.'):
            safe.append(char)
        else:
            safe.append('_')
    return ''.join(safe) or 'agent'
