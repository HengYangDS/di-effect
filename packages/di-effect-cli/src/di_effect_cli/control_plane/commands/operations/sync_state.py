"""Control-plane machine-first sync-state poll command.

Responsibility: emit the compact sync-state contract for host polling without loading full status or
board surfaces.
Usage: call run_sync_state() from CLI or MCP wiring.
Boundary: read-only snapshot projection only; never refreshes presence or mutates control-plane state.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_awareness,
)
from di_effect_cli.control_plane.core.identity import get_agent_id
from di_effect_cli.control_plane.io.output import emit_json
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.state.analysis.control.snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.payload import (
    sync_state_poll_payload,
)
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_sync_state(args: RuntimeNamespace) -> int:
    """Emit one machine-first sync-state poll payload."""
    paths = get_paths()
    snapshot = resolve_control_plane_snapshot(paths=paths)
    agent_id = str(get_agent_id(args) or '').strip()
    base_awareness = getattr(snapshot, 'awareness', {})
    base_awareness = base_awareness if isinstance(base_awareness, dict) else {}
    awareness = (
        base_awareness
        if not agent_id
        else resolve_agent_awareness(snapshot, agent_id, surface='selection')
    )
    payload = sync_state_poll_payload(
        snapshot,
        awareness=awareness,
        base_awareness=base_awareness,
        agent_id=agent_id,
        since_token=str(getattr(args, 'since_token', '') or '').strip(),
    )
    emit_json(payload, json_lines=bool(getattr(args, 'json_lines', False)))
    return 0
