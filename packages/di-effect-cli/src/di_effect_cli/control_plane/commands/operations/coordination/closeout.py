"""Coordination close-first claim narrowing.

Responsibility: enforce tail-close priority before coordination claim mutation.
Usage: imported by ``coordination.command`` during claim target selection.
Boundary: close-first decision only; runtime mutation stays in ``command.py``.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.commands.operations.coordination.scope import (
    coordination_action_matches_tail_close_scope,
)
from di_effect_cli.control_plane.commands.operations.coordination.scope import (
    coordination_claim_scope_preview,
)
from di_effect_cli.control_plane.commands.operations.coordination.scope import (
    coordination_tail_close_task_ids,
)
from di_effect_cli.control_plane.commands.operations.coordination.scope import preview_tokens
from di_effect_cli.control_plane.state.analysis.closeout.plan import resolve_task_closeout_plan
from di_effect_cli.control_plane.state.analysis.closeout.priority import (
    agent_tail_close_priority_entries,
)
from di_effect_cli.control_plane.state.analysis.closeout.priority import tail_close_debt_label
from di_effect_cli.control_plane.state.analysis.closeout.priority import (
    tail_close_entry_detail_text,
)
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def coordination_claim_close_first_resolution(
    *,
    snapshot: object,
    awareness: Dict[str, object],
    agent_id: str,
    matched_actions: List[Dict[str, object]],
    force: bool,
) -> RuntimeNamespace:
    """Return close-first narrowed claim actions plus one blocking error when needed."""
    if force:
        return RuntimeNamespace(
            deferred_actions=[],
            error='',
            matched_actions=list(matched_actions),
            tail_close_entries=[],
        )
    tail_close_entries = agent_tail_close_priority_entries(
        snapshot,
        awareness=awareness,
        agent_id=agent_id,
    )
    tail_close_task_ids = coordination_tail_close_task_ids(tail_close_entries)
    if not tail_close_task_ids:
        return RuntimeNamespace(
            deferred_actions=[],
            error='',
            matched_actions=list(matched_actions),
            tail_close_entries=[],
        )
    close_first_actions: List[Dict[str, object]] = []
    deferred_actions: List[Dict[str, object]] = []
    for action in matched_actions:
        if coordination_action_matches_tail_close_scope(
            action,
            tail_close_task_ids=tail_close_task_ids,
        ):
            close_first_actions.append(action)
        else:
            deferred_actions.append(action)
    if close_first_actions:
        return RuntimeNamespace(
            deferred_actions=deferred_actions,
            error='',
            matched_actions=close_first_actions,
            tail_close_entries=tail_close_entries,
        )
    return RuntimeNamespace(
        deferred_actions=[],
        error=(
            'Agent {} has {} on {}; close {} before claiming coordination on {}. {}'
            'Use --force to override.'
        ).format(
            agent_id,
            tail_close_debt_label(tail_close_entries),
            preview_tokens(tail_close_task_ids, fallback='current tail-close scope'),
            'it' if len(tail_close_task_ids) == 1 else 'them',
            coordination_claim_scope_preview(matched_actions),
            '{} '.format(
                _coordination_tail_close_detail_text(
                    tail_close_entries[0] if tail_close_entries else {},
                    snapshot=snapshot,
                    agent_id=agent_id,
                )
            )
            if tail_close_task_ids
            else '',
        ),
        matched_actions=list(matched_actions),
        tail_close_entries=tail_close_entries,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _coordination_tail_close_detail_text(
    entry: Dict[str, object],
    *,
    snapshot: object,
    agent_id: str,
) -> str:
    return tail_close_entry_detail_text(
        entry,
        snapshot=snapshot,
        agent_id=agent_id,
        resolve_task_closeout_plan_fn=resolve_task_closeout_plan,
    )
