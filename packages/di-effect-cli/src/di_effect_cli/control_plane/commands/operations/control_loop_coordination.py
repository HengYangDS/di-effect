"""Control-loop coordination report adapters.

Responsibility: Bind coordination renderers to runtime reporting and awareness projection.
Usage: Import from watch, autopilot, or focused tests that need rendered loop coordination output.
Boundary: Presentation adapter only; coordination selection and loop mutation stay in their owners.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

import di_effect_cli.control_plane.commands.operations._control_loop.coordination as coordination
import di_effect_cli.control_plane.commands.operations._control_loop.runtime as runtime
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_awareness,
)
from di_effect_cli.control_plane.state.runtime.observation import project_agent_awareness

# ============================================================================
# Public API
# ============================================================================


def emit_candidate_coordination_report(
    prefix: str,
    *,
    snapshot: Optional[object],
    candidate: Optional[Dict[str, object]],
    agent_id: str,
    awareness_override: Optional[Dict[str, object]] = None,
) -> None:
    """Emit one coordination context report for the current candidate."""
    coordination.emit_candidate_coordination_report(
        prefix,
        snapshot=snapshot,
        candidate=candidate,
        agent_id=agent_id,
        awareness_override=awareness_override,
        emit_runtime_report_fn=runtime.emit_runtime_report,
        resolve_report_awareness_fn=_candidate_report_awareness,
    )


def candidate_coordination_actions(
    snapshot: object,
    *,
    task_id: str,
    agent_id: str,
) -> List[Dict[str, object]]:
    """Return actionable coordination rows for one candidate task."""
    return coordination.candidate_coordination_actions(
        snapshot,
        task_id=task_id,
        agent_id=agent_id,
        resolve_report_awareness_fn=_candidate_report_awareness,
    )


def candidate_coordination_line(
    action: Dict[str, object],
    *,
    agent_id: str = '',
) -> str:
    """Render one coordination detail line for runtime reports."""
    return coordination.candidate_coordination_line(action, agent_id=agent_id)


def emit_autopilot_observation_block_report(
    *,
    candidate_task_id: str,
    agent_id: str,
    error: str,
) -> None:
    """Emit one autopilot freshness-block report."""
    coordination.emit_autopilot_observation_block_report(
        candidate_task_id=candidate_task_id,
        agent_id=agent_id,
        error=error,
        emit_runtime_report_fn=runtime.emit_runtime_report,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _candidate_report_awareness(
    snapshot: object,
    *,
    task_id: str,
    agent_id: str,
) -> Dict[str, object]:
    """Return one runtime candidate report awareness payload."""
    task_token = str(task_id or '').strip()
    task_ids = [task_token] if task_token else ()
    return resolve_agent_awareness(
        snapshot,
        agent_id,
        action_label='runtime coordination report for {}'.format(task_token or 'candidate'),
        coordination_task_ids=task_ids,
        project_awareness_fn=project_agent_awareness,
    )
