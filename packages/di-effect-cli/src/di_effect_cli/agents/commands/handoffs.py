"""Control-plane task handoff commands.

Responsibility: Capture structured task handoff capsules for cross-chat recovery.
Usage: Call run_task_handoff() from CLI wiring when one task needs a durable handoff record.
Boundary: Writes only task-scoped handoff artifacts under the local control-plane runtime root.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List

from di_effect_contracts.repo.transition_capsule import build_transition_capsule
from di_effect_contracts.repo.transition_capsule import resolve_transition_capsule_snapshot

from di_effect_cli.agents.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.agents.core.identity import get_agent_id
from di_effect_cli.agents.core.identity import validate_task_id
from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.io.output import fail
from di_effect_cli.agents.io.paths import ensure_layout
from di_effect_cli.agents.io.paths import handoff_json_path
from di_effect_cli.agents.io.paths import handoff_markdown_path
from di_effect_cli.agents.io.paths import path_ref
from di_effect_cli.agents.state.board import sync_board
from di_effect_cli.agents.state.claims import load_claims
from di_effect_cli.agents.state.events import append_event
from di_effect_cli.agents.state.events import load_events
from di_effect_cli.agents.state.executions import bind_task_execution
from di_effect_cli.agents.state.executions import current_execution_for_task
from di_effect_cli.agents.state.executions import load_executions
from di_effect_cli.agents.state.executions import record_task_handoff
from di_effect_cli.agents.state.tasks import build_state
<<<<<<< HEAD
from di_effect_contracts.repo.transition_capsule import build_transition_capsule
from di_effect_contracts.repo.transition_capsule import resolve_transition_capsule_snapshot
||||||| cdf0a5b61
=======
>>>>>>> dev
from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import write_text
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
    execution = bind_task_execution(
        args.task_id,
        agent_id=agent_id,
        disposition='handoff',
        task_branch=str(task.get('task_branch') or (claim or {}).get('task_branch') or '').strip(),
        checkout_root=str((claim or {}).get('checkout_root') or '').strip(),
        checkout_branch=str((claim or {}).get('checkout_branch') or '').strip(),
        checkout_kind=str((claim or {}).get('checkout_kind') or '').strip(),
        primary_root=str((claim or {}).get('primary_root') or '').strip(),
        primary_expected_branch=str((claim or {}).get('primary_expected_branch') or '').strip(),
        expected_checkout_root=str((claim or {}).get('expected_checkout_root') or '').strip(),
        explicit_execution_id=str((claim or {}).get('execution_id') or '').strip(),
    )
    payload = _build_handoff_payload(
        args,
        agent_id=agent_id,
        task=task,
        claim=claim or {},
        execution=execution,
    )
    markdown_path, json_path = _write_handoff_capsule(args.task_id, payload)
    handoff_markdown_ref = path_ref(markdown_path)
    handoff_json_ref = path_ref(json_path)
    execution = record_task_handoff(
        args.task_id,
        agent_id=agent_id,
        handoff_json_ref=handoff_json_ref,
        transition_capsule=payload['transition_capsule'],
        task_branch=str(payload.get('task_branch') or ''),
        checkout_root=str(payload.get('checkout_root') or ''),
        checkout_branch=str(payload.get('checkout_branch') or ''),
        checkout_kind=str(payload.get('checkout_kind') or ''),
        primary_root=str(payload.get('primary_root') or ''),
        primary_expected_branch=str(payload.get('primary_expected_branch') or ''),
        expected_checkout_root=str(payload.get('expected_checkout_root') or ''),
        explicit_execution_id=str(execution.get('execution_id') or ''),
    )
    convergence_error = _handoff_convergence_error(
        task_id=args.task_id,
        markdown_path=markdown_path,
        json_path=json_path,
        handoff_json_ref=handoff_json_ref,
        next_action=str(payload.get('next_action') or ''),
        execution_id=str(execution.get('execution_id') or ''),
    )
    if convergence_error:
        return fail(convergence_error)
    event = {
        'type': 'task.handoff',
        'agent': agent_id,
        'task_id': args.task_id,
        'handoff_json_ref': handoff_json_ref,
        'transition_capsule': payload['transition_capsule'],
        'execution_id': execution['execution_id'],
        'execution_disposition': execution['disposition'],
    }
    append_event(event)
    sync_board()
    if not getattr(args, 'quiet', False):
        emit_line('Wrote handoff markdown: {0}'.format(handoff_markdown_ref))
        emit_line('Wrote handoff JSON: {0}'.format(handoff_json_ref))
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
    execution: Dict,
) -> Dict[str, object]:
    updated = now_ts()
    task_id = str(task.get('id') or '')
    task_branch = str(task.get('task_branch') or claim.get('task_branch') or '')
    last_step = str(getattr(args, 'last_step', '') or '').strip()
    next_action = str(getattr(args, 'next_action', '') or '').strip()
    blockers = _normalize_list(getattr(args, 'blocker', None))
    evidence_refs = _normalize_list(getattr(args, 'evidence_ref', None))
    spec_refs = _normalize_list(getattr(args, 'spec_ref', None))
    rollback_hint = str(getattr(args, 'rollback_hint', '') or '').strip() or (
        'Reconcile task state, then resume from the recorded next action.'
    )
    transition_capsule = build_transition_capsule(
        updated=updated,
        actor_id=agent_id,
        branch=str(claim.get('checkout_branch') or task_branch),
        subject_kind='task',
        subject_id=task_id,
        status=str(task.get('status') or ''),
        task_branch=task_branch,
        execution_id=str(execution.get('execution_id') or ''),
        execution_disposition=str(execution.get('disposition') or ''),
        checkout_root=str(claim.get('checkout_root') or ''),
        checkout_branch=str(claim.get('checkout_branch') or ''),
        checkout_kind=str(claim.get('checkout_kind') or ''),
        primary_root=str(claim.get('primary_root') or ''),
        primary_expected_branch=str(claim.get('primary_expected_branch') or ''),
        expected_checkout_root=str(claim.get('expected_checkout_root') or ''),
        last_step=last_step,
        next_action=next_action,
        rollback_hint=rollback_hint,
        blockers=blockers,
        spec_refs=spec_refs,
        evidence_refs=evidence_refs,
    )
    return {
        'task_id': task_id,
        'title': str(task.get('title') or ''),
        'status': str(transition_capsule.get('status') or ''),
        'scope': str(task.get('scope') or ''),
        'task_branch': str(transition_capsule.get('task_branch') or ''),
        'execution_id': str(transition_capsule.get('execution_id') or ''),
        'execution_disposition': str(transition_capsule.get('execution_disposition') or ''),
        'agent_id': agent_id,
        'updated': str(transition_capsule.get('updated') or ''),
        'checkout_root': str(transition_capsule.get('checkout_root') or ''),
        'checkout_branch': str(transition_capsule.get('checkout_branch') or ''),
        'checkout_kind': str(transition_capsule.get('checkout_kind') or ''),
        'primary_root': str(transition_capsule.get('primary_root') or ''),
        'primary_expected_branch': str(transition_capsule.get('primary_expected_branch') or ''),
        'expected_checkout_root': str(transition_capsule.get('expected_checkout_root') or ''),
        'last_step': str(transition_capsule.get('last_step') or ''),
        'next_action': str(transition_capsule.get('next_action') or ''),
        'blockers': list(transition_capsule.get('blockers') or []),
        'evidence_refs': list(transition_capsule.get('evidence_refs') or []),
        'spec_refs': list(transition_capsule.get('spec_refs') or []),
        'rollback_hint': str(transition_capsule.get('rollback_hint') or ''),
        'transition_capsule': transition_capsule,
    }


def _write_handoff_capsule(task_id: str, payload: Dict[str, object]) -> tuple:
    markdown_path = handoff_markdown_path(task_id)
    json_path = handoff_json_path(task_id)
    write_text(markdown_path, _render_handoff_markdown(payload), encoding='utf-8', newline='\n')
    write_json_document(
        json_path,
        payload,
        indent=2,
        sort_keys=True,
        ensure_ascii=True,
        encoding='utf-8',
        newline='\n',
    )
    return markdown_path, json_path


def _handoff_convergence_error(
    *,
    task_id: str,
    markdown_path: Path,
    json_path: Path,
    handoff_json_ref: str,
    next_action: str,
    execution_id: str,
) -> str:
    """Return one post-write convergence error for handoff projection state."""
    normalized_execution_id = str(execution_id or '').strip()
    normalized_next_action = str(next_action or '').strip()
    payload_error = _handoff_payload_convergence_error(
        task_id=task_id,
        markdown_path=markdown_path,
        json_path=json_path,
        execution_id=normalized_execution_id,
        next_action=normalized_next_action,
    )
    if payload_error:
        return payload_error
    execution = current_execution_for_task(task_id, executions=load_executions()) or {}
    return _handoff_execution_convergence_error(
        task_id=task_id,
        execution=execution,
        execution_id=normalized_execution_id,
        handoff_json_ref=handoff_json_ref,
        next_action=normalized_next_action,
    )


def _handoff_payload_convergence_error(
    *,
    task_id: str,
    markdown_path: Path,
    json_path: Path,
    execution_id: str,
    next_action: str,
) -> str:
    """Return one handoff payload projection error, if present."""
    if not markdown_path.is_file():
        return 'Handoff convergence failed for {0}: markdown missing.'.format(task_id)
    if not json_path.is_file():
        return 'Handoff convergence failed for {0}: json missing.'.format(task_id)
    try:
        payload = load_json_mapping(json_path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return 'Handoff convergence failed for {0}: json unreadable.'.format(task_id)
    capsule = payload.get('transition_capsule')
    if not isinstance(capsule, dict):
        return 'Handoff convergence failed for {0}: transition capsule missing.'.format(task_id)
    checks = (
        (
            str(payload.get('execution_id') or '').strip(),
            execution_id,
            'json execution mismatch.',
        ),
        (
            str(payload.get('next_action') or '').strip(),
            next_action,
            'json next action mismatch.',
        ),
        (
            str(capsule.get('execution_id') or '').strip(),
            execution_id,
            'capsule execution mismatch.',
        ),
        (
            str(capsule.get('next_action') or '').strip(),
            next_action,
            'capsule next action mismatch.',
        ),
    )
    for actual, expected, detail in checks:
        if actual != expected:
            return 'Handoff convergence failed for {0}: {1}'.format(task_id, detail)
    return ''


def _handoff_execution_convergence_error(
    *,
    task_id: str,
    execution: Dict,
    execution_id: str,
    handoff_json_ref: str,
    next_action: str,
) -> str:
    """Return one execution-registry convergence error for the written handoff."""
    capsule = resolve_transition_capsule_snapshot(execution)
    if str(execution.get('execution_id') or '').strip() != execution_id:
        return 'Handoff convergence failed for {0}: execution registry mismatch.'.format(task_id)
    if str(execution.get('disposition') or '').strip() != 'handoff':
        return 'Handoff convergence failed for {0}: execution registry is not handoff.'.format(
            task_id
        )
    if str(capsule.get('execution_id') or '').strip() != execution_id:
        return 'Handoff convergence failed for {0}: execution capsule mismatch.'.format(task_id)
    if str(execution.get('handoff_json_ref') or '').strip() != handoff_json_ref:
        return 'Handoff convergence failed for {0}: execution handoff json ref mismatch.'.format(
            task_id
        )
    if str(capsule.get('next_action') or '').strip() != next_action:
        return 'Handoff convergence failed for {0}: execution capsule next action mismatch.'.format(
            task_id
        )
    return ''


def _render_handoff_markdown(payload: Dict[str, object]) -> str:
    capsule = resolve_transition_capsule_snapshot(payload)
    blockers = list(capsule.get('blockers') or [])
    evidence_refs = list(capsule.get('evidence_refs') or [])
    spec_refs = list(capsule.get('spec_refs') or [])
    lines = [
<<<<<<< HEAD
        '# Task Handoff: {0}'.format(capsule.get('subject_id') or payload.get('task_id', 'unknown')),
||||||| cdf0a5b61
        '# Task Handoff: {0}'.format(payload.get('task_id', 'unknown')),
=======
        '# Task Handoff: {0}'.format(
            capsule.get('subject_id') or payload.get('task_id', 'unknown')
        ),
>>>>>>> dev
        '',
        '- **Updated**: {0}'.format(capsule.get('updated', '')),
        '- **Agent**: {0}'.format(capsule.get('actor_id') or payload.get('agent_id', '')),
        '- **Execution**: {0}'.format(capsule.get('execution_id', '')),
        '- **Execution Disposition**: {0}'.format(capsule.get('execution_disposition', '')),
        '- **Task Branch**: {0}'.format(capsule.get('task_branch', '')),
        '- **Checkout**: {0}'.format(capsule.get('checkout_root', '')),
        '- **Checkout Branch**: {0}'.format(capsule.get('checkout_branch', '')),
        '- **Primary Root**: {0}'.format(capsule.get('primary_root', '')),
        '- **Primary Branch**: {0}'.format(capsule.get('primary_expected_branch', '')),
        '- **Status**: {0}'.format(capsule.get('status', '')),
        '',
        '---',
        '',
        '## Last Completed Step',
        '',
        str(capsule.get('last_step') or ''),
        '',
        '---',
        '',
        '## Next Action',
        '',
        str(capsule.get('next_action') or ''),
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
            str(capsule.get('rollback_hint') or ''),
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
