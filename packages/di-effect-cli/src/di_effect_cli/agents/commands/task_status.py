"""Control-plane task status command handler.

Responsibility: Render the board or JSON task status payload for the control plane.
Usage: Call run_status() from CLI wiring.
Boundary: Read-only status projection; delegates persistence and rendering helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from types import SimpleNamespace
from typing import Any
from typing import Dict
from typing import Optional

from di_effect_cli.agents.commands.task_contracts import task_responsible_agent_id
from di_effect_cli.agents.core.time import parse_ts
from di_effect_cli.agents.io.output import emit_json
from di_effect_cli.agents.io.paths import get_paths
from di_effect_cli.agents.state.board import sync_board
from di_effect_cli.agents.state.claims import load_claims
from di_effect_cli.agents.state.coordination import build_coordination_state
from di_effect_cli.agents.state.events import load_events
from di_effect_cli.agents.state.execution_mode import build_execution_mode
from di_effect_cli.agents.state.projection import build_state_projection
from di_effect_cli.agents.state.projection import state_projection_counts
from di_effect_cli.agents.state.tasks import build_state
from di_effect_cli.agents.state.tasks import status_counts
from di_effect_tooling.cli.output import emit_line

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'run_status',
]

# ============================================================================
# Public API
# ============================================================================


def run_status(args: SimpleNamespace) -> int:
    """Print the current control-plane board view.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Exit code.
    """
    sync_board()
    json_lines = bool(getattr(args, 'json_lines', False))
    json_output = bool(getattr(args, 'json', False) or json_lines)
    if json_output:
        events = load_events()
        tasks, _ = build_state(events)
        claims = load_claims()
        coordination = build_coordination_state(tasks, claims)
        projection = build_state_projection(tasks, claims, events)
        counts = status_counts(tasks)
        execution_mode = build_execution_mode(local_task_count=len(tasks))
        payload = {
            'summary': {
                'total': sum(counts.values()),
                'now': counts['now'],
                'next': counts['next'],
                'blocked': counts['blocked'],
                'done': counts['done'],
                'claims': len(claims),
                'stale_claims': len([claim for claim in claims.values() if claim.get('stale')]),
                'coordination_warnings': len(coordination['warnings']),
                'state_projection': state_projection_counts(projection),
            },
            'execution_mode': execution_mode,
            'tasks': [
                _status_task_payload(
                    tasks[task_id],
                    claims.get(task_id),
                    projection.get(task_id),
                    coordination['tasks'].get(task_id),
                )
                for task_id in sorted(tasks)
            ],
        }
        emit_json(payload, json_lines=json_lines)
        return 0
    board_file = get_paths().board_file
    if board_file.exists():
        emit_line(board_file.read_text(encoding='utf-8'), stream=sys.stdout)
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _status_task_payload(
    task: Dict[str, Any],
    claim: Optional[Dict[str, Any]],
    projected: Optional[Dict[str, Any]],
    coordination: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    payload = {
        'task_id': task.get('id') or '',
        'title': task.get('title') or '',
        'status': task.get('status') or 'next',
        'task_branch': task.get('task_branch') or '',
        'scope': task.get('scope') or '',
        'priority': int(task.get('priority') or 0),
        'depends_on_task_ids': list(task.get('depends_on_task_ids') or []),
        'context_refs': list(task.get('context_refs') or []),
        'files': list(task.get('files') or []),
        'shared_files': list(task.get('shared_files') or []),
        'responsible_agent_id': task_responsible_agent_id(task),
        'shared_file_owner_task_id': task.get('shared_file_owner_task_id') or '',
        'commit_cadence_minutes': int(task.get('commit_cadence_minutes') or 0),
        'handoff_ref': task.get('handoff_ref') or '',
        'handoff_json_ref': task.get('handoff_json_ref') or '',
        'handoff_next_action': task.get('handoff_next_action') or '',
        'handoff_updated': task.get('handoff_updated'),
        'last_commit_ts': task.get('last_commit_ts'),
        'last_push_ts': task.get('last_push_ts'),
        'push_pending': _push_pending(task),
    }
    if claim:
        payload['claim'] = {
            'agent': claim.get('agent') or 'unknown',
            'stale': bool(claim.get('stale')),
            'ttl_minutes': int(claim.get('ttl_minutes') or 0),
            'task_branch': claim.get('task_branch') or '',
            'checkout_root': claim.get('checkout_root') or '',
            'checkout_branch': claim.get('checkout_branch') or '',
            'checkout_kind': claim.get('checkout_kind') or '',
            'expected_checkout_root': claim.get('expected_checkout_root') or '',
        }
    else:
        payload['claim'] = None
    payload['coordination'] = coordination or {}
    payload['state_projection'] = projected or {}
    return payload


def _push_pending(task: Dict[str, Any]) -> bool:
    """Return whether task commit state is ahead of the last push marker.

    Args:
        task (Dict[str, Any]): Stored task payload.

    Returns:
        bool: True when a commit exists after the latest push marker.
    """
    last_commit = parse_ts(task.get('last_commit_ts'))
    if not last_commit:
        return False
    last_push = parse_ts(task.get('last_push_ts'))
    if not last_push:
        return True
    return last_commit > last_push
