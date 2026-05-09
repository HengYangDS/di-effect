"""Commit mutation gate resolution."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping

from di_effect_compat.typing.dynamic import DynamicValue

from .coordination import coordination_task_ids

# ============================================================================
# Public API
# ============================================================================


def resolve_commit_mutation_gate(
    *,
    deps: Mapping[str, DynamicValue],
    snapshot: DynamicValue,
    agent_id: str,
    task_id: str,
    task_data: Dict[str, DynamicValue],
) -> Dict[str, DynamicValue]:
    """Return one unified mutation gate payload before commit-side mutations."""
    return deps['resolve_agent_mutation_gate'](
        snapshot,
        agent_id,
        action_label=f'commit workflow for {task_id}',
        coordination_task_ids=coordination_task_ids(task_id),
        extra_context_refs=task_data.get('context_refs') or (),
        force=False,
        force_available=False,
        require_current_heartbeat=True,
        project_awareness_fn=deps['project_agent_awareness'],
    )
