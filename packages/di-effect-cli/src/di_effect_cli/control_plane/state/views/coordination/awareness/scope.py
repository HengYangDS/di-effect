"""Observation follow-up scope projection.

Responsibility: Derive the minimal task and context scope for observing coordination state.
Usage: Import when a caller needs reusable observe command scope facts.
Boundary: Pure projection only; no rendering beyond stable token selection.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.sequences.text import collect_value_tokens
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Public API
# ============================================================================


def observation_followup_scope(
    agent_view: Dict[str, object],
    *,
    task_id: str = '',
    extra_task_ids: object = (),
    extra_context_refs: object = (),
) -> Dict[str, List[str]]:
    """Return the canonical observation follow-up scope for one agent view."""
    return {
        'task_ids': _observation_followup_task_ids(
            agent_view,
            task_id=task_id,
            extra_task_ids=extra_task_ids,
        ),
        'context_refs': _observation_followup_context_refs(
            agent_view,
            extra_context_refs=extra_context_refs,
        ),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _observation_followup_task_ids(
    agent_view: Dict[str, object],
    *,
    task_id: str,
    extra_task_ids: object,
) -> List[str]:
    task_token = text_token(task_id)
    sync_target_task_ids = [
        sync_task_id
        for target in mapping_list(agent_view.get('sync_targets'))
        for sync_task_id in list_tokens(target.get('task_ids'))
    ]
    return collect_value_tokens(
        [task_token] if task_token else [],
        extra_task_ids,
        agent_view.get('coordination_task_ids'),
        agent_view.get('active_task_ids'),
        agent_view.get('handoff_task_ids'),
        agent_view.get('closeout_gap_task_ids'),
        agent_view.get('conflict_task_ids'),
        sync_target_task_ids,
    )


def _observation_followup_context_refs(
    agent_view: Dict[str, object],
    *,
    extra_context_refs: object,
) -> List[str]:
    sync_target_context_refs = [
        context_ref
        for target in mapping_list(agent_view.get('sync_targets'))
        for context_ref in list_tokens(target.get('context_refs'))
    ]
    return collect_value_tokens(
        extra_context_refs,
        agent_view.get('coordination_context_refs'),
        agent_view.get('active_context_refs'),
        sync_target_context_refs,
    )
