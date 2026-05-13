"""Lease mutation helper routines.

Responsibility: provide shared checkout/session and mutation-finalization helpers for lease flows.
Usage: import through the lease runtime boundary to keep public command handlers focused.
Boundary: Owns only shared lease mutation support; public lease APIs stay in `leases.py`.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.commands.operations.observation.command import (
    finalize_agent_observation_sync,
)
from di_effect_compat.typing.dynamic import DynamicValue

# ============================================================================
# Public API
# ============================================================================


def shared_paths_or_exit(
    current_agent_id: object = None, *, deps: DynamicValue
) -> Tuple[DynamicValue, Optional[int]]:
    """Return resolved paths and one fail exit code for shared-checkout conflicts."""
    paths = deps.get_paths()
    session_error = deps.checkout_single_writer_error(paths.root, current_agent_id=current_agent_id)
    if not session_error:
        return paths, None
    return paths, deps.fail(session_error)


def finalize_lease_mutation(
    *,
    agent_id: str,
    paths: DynamicValue,
    coordination_task_ids: object = (),
    deps: DynamicValue,
) -> None:
    """Acknowledge the latest lease mutation and refresh derived views."""
    finalize_agent_observation_sync(
        agent_id,
        paths=paths,
        resolve_snapshot_fn=deps.resolve_control_plane_snapshot,
        ack_observation_fn=deps.ack_agent_observation,
        sync_control_plane_views_fn=deps.sync_control_plane_views,
        coordination_task_ids=coordination_task_ids,
        preserve_empty_task_ids=True,
    )
