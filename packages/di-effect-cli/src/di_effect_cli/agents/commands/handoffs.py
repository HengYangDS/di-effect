"""Control-plane task handoff commands.

Responsibility: Capture structured task handoff capsules for cross-chat recovery.
Usage: Call run_task_handoff() from CLI wiring when one task needs a durable handoff record.
Boundary: Writes only task-scoped handoff artifacts under the local control-plane runtime root.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List

from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.identity import validate_task_id
from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.io.output import fail
from di_effect_cli.agents.io.paths import ensure_layout
from di_effect_cli.agents.io.paths import get_paths
from di_effect_cli.agents.state.board import sync_board
from di_effect_cli.agents.state.claims import load_claims
from di_effect_cli.agents.state.events import append_event
from di_effect_cli.agents.state.events import load_events
from di_effect_cli.agents.state.tasks import build_state
from di_effect_tooling.cli.output import emit_line

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'run_task_handoff',
]

# ============================================================================
# Public API
# ============================================================================


def run_task_handoff(args: SimpleNamespace) -> int:
    """Write one structured handoff capsule for a task.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Exit code.
    """
    error = validate_task_id(args.task_id)
    if error:
        return fail(error)
    agent_id = get_agent_id(args)
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    last_step = str(getattr(args, 'last_step', '') or '').strip()
    next_action = str(getattr(args, 'next_action', '') or '').strip()
    if not last_step:
        return fail('Last step cannot be empty.')
    if not next_action:
        return fail('Next action cannot be empty.')
    ensure_layout()
    tasks, _ = build_state(load_events())
    task = tasks.get(args.task_id)
    if task is None:
        return fail('Task not found. Use task add first.')
    claims = load_claims()
    claim = claims.get(args.task_id)
    if claim and claim.get('agent') not in ('', agent_id) and not getattr(args, 'force', False):
        return fail(
            'Task {0} is claimed by {1}. Use --force to override.'.format(
                args.task_id,
                claim.get('agent') or 'unknown',
            )
        )
    payload = _build_handoff_payload(args, agent_id=agent_id, task=task, claim=claim or {})
    markdown_path, json_path = _write_handoff_capsule(args.task_id, payload)
    event = {
        'type': 'task.handoff',
        'agent': agent_id,
        'task_id': args.task_id,
        'handoff_ref': _relative_to_repo(markdown_path),
        'handoff_json_ref': _relative_to_repo(json_path),
        'handoff_next_action': payload['next_action'],
        'handoff_updated': payload['updated'],
    }
    append_event(event)
    sync_board()
    if not getattr(args, 'quiet', False):
        emit_line('Wrote handoff: {0}'.format(_relative_to_repo(markdown_path)))
        emit_line('Wrote handoff JSON: {0}'.format(_relative_to_repo(json_path)))
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _build_handoff_payload(
    args: SimpleNamespace,
    *,
    agent_id: str,
    task: Dict,
    claim: Dict,
) -> Dict[str, object]:
    updated = now_ts()
    return {
        'task_id': str(task.get('id') or ''),
        'title': str(task.get('title') or ''),
        'status': str(task.get('status') or ''),
        'scope': str(task.get('scope') or ''),
        'task_branch': str(task.get('task_branch') or claim.get('task_branch') or ''),
        'agent_id': agent_id,
        'updated': updated,
        'checkout_root': str(claim.get('checkout_root') or ''),
        'checkout_branch': str(claim.get('checkout_branch') or ''),
        'checkout_kind': str(claim.get('checkout_kind') or ''),
        'expected_checkout_root': str(claim.get('expected_checkout_root') or ''),
        'last_step': str(getattr(args, 'last_step', '') or '').strip(),
        'next_action': str(getattr(args, 'next_action', '') or '').strip(),
        'blockers': _normalize_list(getattr(args, 'blocker', None)),
        'evidence_refs': _normalize_list(getattr(args, 'evidence_ref', None)),
        'spec_refs': _normalize_list(getattr(args, 'spec_ref', None)),
        'rollback_hint': str(getattr(args, 'rollback_hint', '') or '').strip()
        or 'Reconcile task state, then resume from the recorded next action.',
    }


def _write_handoff_capsule(task_id: str, payload: Dict[str, object]) -> tuple:
    paths = get_paths()
    markdown_path = paths.handoffs_dir / '{0}.md'.format(task_id)
    json_path = paths.handoffs_dir / '{0}.json'.format(task_id)
    markdown_path.write_text(_render_handoff_markdown(payload), encoding='utf-8', newline='\n')
    json_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
        newline='\n',
    )
    return markdown_path, json_path


def _render_handoff_markdown(payload: Dict[str, object]) -> str:
    blockers = payload.get('blockers') if isinstance(payload.get('blockers'), list) else []
    evidence_refs = (
        payload.get('evidence_refs') if isinstance(payload.get('evidence_refs'), list) else []
    )
    spec_refs = payload.get('spec_refs') if isinstance(payload.get('spec_refs'), list) else []
    lines = [
        '# Task Handoff: {0}'.format(payload.get('task_id', 'unknown')),
        '',
        '- **Updated**: {0}'.format(payload.get('updated', '')),
        '- **Agent**: {0}'.format(payload.get('agent_id', '')),
        '- **Task Branch**: {0}'.format(payload.get('task_branch', '')),
        '- **Checkout**: {0}'.format(payload.get('checkout_root', '')),
        '- **Checkout Branch**: {0}'.format(payload.get('checkout_branch', '')),
        '- **Status**: {0}'.format(payload.get('status', '')),
        '',
        '---',
        '',
        '## Last Completed Step',
        '',
        str(payload.get('last_step') or ''),
        '',
        '---',
        '',
        '## Next Action',
        '',
        str(payload.get('next_action') or ''),
        '',
        '---',
        '',
        '## Blockers',
        '',
    ]
    if blockers:
        lines.extend(['- {0}'.format(item) for item in blockers])
    else:
        lines.append('- None')
    lines.extend(
        [
            '',
            '---',
            '',
            '## Evidence References',
            '',
        ]
    )
    if evidence_refs:
        lines.extend(['- {0}'.format(item) for item in evidence_refs])
    else:
        lines.append('- None')
    lines.extend(
        [
            '',
            '---',
            '',
            '## Spec References',
            '',
        ]
    )
    if spec_refs:
        lines.extend(['- {0}'.format(item) for item in spec_refs])
    else:
        lines.append('- None')
    lines.extend(
        [
            '',
            '---',
            '',
            '## Rollback Hint',
            '',
            str(payload.get('rollback_hint') or ''),
            '',
        ]
    )
    return '\n'.join(lines)


def _normalize_list(value: object) -> List[str]:
    if value is None:
        return []
    raw_items = [str(item) for item in value] if isinstance(value, (list, tuple)) else [str(value)]
    items: List[str] = []
    for raw in raw_items:
        token = raw.strip()
        if token and token not in items:
            items.append(token)
    return items


def _relative_to_repo(path: Path) -> str:
    root = get_paths().root
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
