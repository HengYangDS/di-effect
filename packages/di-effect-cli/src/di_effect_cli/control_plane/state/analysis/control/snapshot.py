"""Control-plane status snapshot aggregation.

Responsibility: Materialize the canonical control-plane read model used by board, status, and doctor surfaces.
Usage: Import resolve_control_plane_snapshot() when a read-only command needs the current control-plane snapshot.
Boundary: Read-only aggregation of control-plane state; no rendering or mutation side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import cast

from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.state.analysis.awareness.model import build_coordination_awareness
from di_effect_cli.control_plane.state.analysis.control.convergence import (
    build_convergence_snapshot,
)
from di_effect_cli.control_plane.state.analysis.control.coordination import build_coordination_state
from di_effect_cli.control_plane.state.analysis.execution.mode import build_execution_mode
from di_effect_cli.control_plane.state.analysis.task.states import build_state_projection
from di_effect_cli.control_plane.state.analysis.task.states import state_projection_counts
from di_effect_cli.control_plane.state.runtime.coordination import enrich_coordination_awareness
from di_effect_cli.control_plane.state.runtime.presence import load_agent_heartbeats
from di_effect_cli.control_plane.state.storage.events import load_events
from di_effect_cli.control_plane.state.storage.leases import load_leases
from di_effect_cli.control_plane.state.storage.tasks import build_state
from di_effect_cli.control_plane.state.storage.tasks import status_counts
from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.task_execution.store.registry import current_executions_by_task
from di_effect_tooling.repo.task_execution.store.registry import load_executions

# ============================================================================
# Public API
# ============================================================================


@frozen
class ControlPlaneSnapshot:
    """Canonical control-plane read model for status and diagnostics surfaces."""

    paths: RuntimeNamespace
    events: List[Dict[str, Any]]
    tasks: Dict[str, Dict[str, Any]]
    notes: List[Dict[str, Any]]
    executions: Dict[str, Dict[str, Any]]
    task_executions: Dict[str, Dict[str, Any]]
    leases: Dict[str, Dict[str, Any]]
    heartbeats: List[Dict[str, Any]]
    coordination: Dict[str, Any]
    awareness: Dict[str, Any]
    projection: Dict[str, Dict[str, Any]]
    status_counts: Dict[str, int]
    projection_counts: Dict[str, int]
    execution_mode: Dict[str, object]
    convergence: Dict[str, object]


def resolve_control_plane_snapshot(
    *,
    paths: Optional[object] = None,
) -> ControlPlaneSnapshot:
    """Return the canonical current control-plane read snapshot."""
    runtime_paths = cast(RuntimeNamespace, paths) if paths is not None else get_paths()
    events = load_events(paths=runtime_paths)
    tasks, notes = build_state(events)
    executions = load_executions(store=runtime_paths.execution_store)
    task_executions = current_executions_by_task(executions=executions)
    leases = load_leases(
        paths=runtime_paths,
        executions=executions,
        task_executions=task_executions,
    )
    heartbeats = load_agent_heartbeats(paths=runtime_paths)
    coordination = build_coordination_state(tasks, leases)
    awareness = build_coordination_awareness(
        tasks,
        leases,
        events,
        coordination,
        heartbeats,
        paths=runtime_paths,
        task_executions=task_executions,
    )
    awareness = enrich_coordination_awareness(awareness, paths=runtime_paths)
    projection = build_state_projection(tasks, leases, events)
    convergence = build_convergence_snapshot(
        paths=runtime_paths,
        heartbeats=heartbeats,
    )
    return ControlPlaneSnapshot(
        paths=runtime_paths,
        events=events,
        tasks=tasks,
        notes=notes,
        executions=executions,
        task_executions=task_executions,
        leases=leases,
        heartbeats=heartbeats,
        coordination=coordination,
        awareness=awareness,
        projection=projection,
        status_counts=status_counts(tasks),
        projection_counts=state_projection_counts(projection),
        execution_mode=build_execution_mode(local_task_count=len(tasks)),
        convergence=convergence,
    )
