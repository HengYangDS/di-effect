"""Control-plane task status command handler.

Responsibility: Render the board or JSON task status payload for the control plane.
Usage: Call run_status() from CLI wiring.
Boundary: Status projection/output; refreshes current-agent presence before rendering when agent id
is available.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

from attrs import evolve
from attrs import has

from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_awareness,
)
from di_effect_cli.control_plane.commands.tasking.validation import task_responsible_agent_id
from di_effect_cli.control_plane.core.identity import get_agent_id
from di_effect_cli.control_plane.core.time import parse_ts
from di_effect_cli.control_plane.io.output import emit_json
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.payload.coercion import object_list
from di_effect_cli.control_plane.state.analysis.closeout.plan import (
    resolve_task_closeout_plan_sources,
)
from di_effect_cli.control_plane.state.analysis.control.snapshot import ControlPlaneSnapshot
from di_effect_cli.control_plane.state.analysis.control.snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.control_plane.state.analysis.execution.continuity import (
    resolve_task_continuity_snapshot,
)
from di_effect_cli.control_plane.state.analysis.task.completion_claims import (
    completion_claims_from_closeout_plan,
)
from di_effect_cli.control_plane.state.analysis.task.completion_claims import (
    resolve_completion_claim_context,
)
from di_effect_cli.control_plane.state.runtime.directives import load_runtime_directive
from di_effect_cli.control_plane.state.runtime.observation import refresh_agent_presence
from di_effect_cli.control_plane.state.views.board import render_board_text
from di_effect_cli.control_plane.state.views.coordination.awareness.views import (
    filtered_awareness_payload,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.views import (
    selected_agent_observation_warning,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.payload import (
    sync_state_payload,
)
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_snapshot
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.control_plane.checkout import canonical_checkout_metadata
from di_effect_tooling.repo.control_plane.convergence import convergence_remediation
from di_effect_tooling.repo.control_plane.directives import summarize_directive_compliance
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_status(args: RuntimeNamespace) -> int:
    """Print the current control-plane board view."""
    paths = get_paths()
    json_lines = bool(getattr(args, 'json_lines', False))
    json_output = bool(getattr(args, 'json', False) or json_lines)
    agent_id = str(get_agent_id(args) or '').strip()
    snapshot = resolve_control_plane_snapshot(paths=paths)
    presence_warnings: list[str] = []
    if agent_id:
        try:
            refresh_agent_presence(agent_id, snapshot, enforce_single_writer=False)
        except RuntimeError as exc:
            presence_warnings.append(f'Agent presence refresh skipped: {exc}')
        else:
            snapshot = _resolve_control_plane_snapshot_after_presence(paths=paths)
    awareness = _output_awareness(snapshot, agent_id=agent_id)
    if json_output:
        awareness_payload = filtered_awareness_payload(awareness, agent_id=agent_id)
        directive_summary = summarize_directive_compliance(
            load_runtime_directive(paths=snapshot.paths),
            snapshot.tasks,
            snapshot.heartbeats,
        )
        warnings = text_tokens(
            [
                *presence_warnings,
                *_status_warnings(snapshot, awareness=awareness, agent_id=agent_id),
            ]
        )
        completion_claim_context = resolve_completion_claim_context(snapshot.paths.root)
        payload = {
            'summary': {
                'total': sum(snapshot.status_counts.values()),
                'now': snapshot.status_counts['now'],
                'next': snapshot.status_counts['next'],
                'blocked': snapshot.status_counts['blocked'],
                'done': snapshot.status_counts['done'],
                'leases': len(snapshot.leases),
                'stale_leases': len(
                    [lease for lease in snapshot.leases.values() if lease.get('stale')]
                ),
                'coordination_warnings': len(snapshot.coordination['warnings']),
                'state_projection': snapshot.projection_counts,
                'awareness': awareness_payload.get('summary') or {},
            },
            'execution_mode': snapshot.execution_mode,
            'convergence': getattr(snapshot, 'convergence', {}),
            'remediation': convergence_remediation(getattr(snapshot, 'convergence', {})),
            'directive': directive_summary or None,
            'sync_state': sync_state_payload(snapshot, awareness=awareness, agent_id=agent_id),
            'awareness': awareness_payload,
            'warnings': warnings,
            'tasks': [
                _status_task_payload(
                    snapshot.tasks[task_id],
                    snapshot.leases.get(task_id),
                    snapshot.projection.get(task_id),
                    snapshot.coordination['tasks'].get(task_id),
                    execution=snapshot.task_executions.get(task_id),
                    root=snapshot.paths.root,
                    handoffs_dir=snapshot.paths.handoffs_dir,
                    completion_claim_context=completion_claim_context,
                )
                for task_id in sorted(snapshot.tasks)
            ],
        }
        emit_json(payload, json_lines=json_lines)
        return 0
    emit_line(
        render_board_text(snapshot=_snapshot_with_awareness(snapshot, awareness)),
        stream=sys.stdout,
    )
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_control_plane_snapshot_after_presence(
    *, paths: RuntimeNamespace
) -> ControlPlaneSnapshot:
    """Return a fresh snapshot after presence refresh, tolerating simple test resolvers."""
    try:
        return resolve_control_plane_snapshot(paths=paths)
    except TypeError:
        return resolve_control_plane_snapshot()


def _status_task_payload(
    task: dict[str, object],
    lease: dict[str, object] | None,
    projected: dict[str, object] | None,
    coordination: dict[str, object] | None,
    execution: dict[str, object] | None,
    *,
    root: Path,
    handoffs_dir: Path | None,
    completion_claim_context: dict[str, object] | None = None,
) -> dict[str, object]:
    continuity = resolve_task_continuity_snapshot(
        task,
        root=root,
        handoffs_dir=handoffs_dir,
        execution=execution,
    )
    transition_capsule = continuity.transition_capsule
    closeout_plan = resolve_task_closeout_plan_sources(
        task,
        task_id=str(task.get('id') or '').strip(),
        lease=lease,
        execution=execution,
        root=root,
        handoffs_dir=handoffs_dir,
        continuity=continuity,
    )
    closeout_gap_fields = object_list(closeout_plan.get('closeout_gap_fields'))
    payload = {
        'task_id': task.get('id') or '',
        'title': task.get('title') or '',
        'status': task.get('status') or 'next',
        'task_branch': task.get('task_branch') or '',
        'scope': task.get('scope') or '',
        'priority': int_token(task.get('priority')),
        'depends_on_task_ids': object_list(task.get('depends_on_task_ids')),
        'context_refs': object_list(task.get('context_refs')),
        'files': object_list(task.get('files')),
        'shared_files': object_list(task.get('shared_files')),
        'responsible_agent_id': task_responsible_agent_id(task),
        'shared_file_owner_task_id': task.get('shared_file_owner_task_id') or '',
        'commit_cadence_minutes': int_token(task.get('commit_cadence_minutes')),
        'handoff_json_ref': continuity.handoff_json_ref,
        'closeout_ready': bool(closeout_plan.get('closeout_ready')),
        'closeout_gap_fields': closeout_gap_fields,
        'closeout_plan': closeout_plan or {},
        'completion_claims': completion_claims_from_closeout_plan(
            closeout_plan,
            root=root,
            task_branch=text_token(task.get('task_branch')),
            evidence_context=completion_claim_context,
        ),
        'last_commit_ts': task.get('last_commit_ts'),
        'last_push_ts': task.get('last_push_ts'),
        'push_pending': _push_pending(task),
        'transition_capsule': transition_capsule,
        **normalize_task_kernel_metadata_snapshot(task),
    }
    if lease:
        lease_checkout = canonical_checkout_metadata(lease)
        payload['lease'] = {
            'agent': lease.get('agent') or 'unknown',
            'stale': bool(lease.get('stale')),
            'ttl_minutes': int_token(lease.get('ttl_minutes')),
            'task_branch': lease.get('task_branch') or '',
            'forced': bool(lease.get('forced')),
            'force_override_reasons': object_list(lease.get('force_override_reasons')),
            'force_note': str(lease.get('force_note') or '').strip(),
            'checkout_root': lease_checkout['checkout_root'],
            'checkout_branch': lease_checkout['checkout_branch'],
            'checkout_kind': lease_checkout['checkout_kind'],
            'expected_checkout_root': lease_checkout.get('expected_checkout_root', ''),
        }
    else:
        payload['lease'] = None
    payload['coordination'] = coordination or {}
    payload['state_projection'] = projected or {}
    return payload


def _push_pending(task: dict[str, object]) -> bool:
    """Return whether task commit state is ahead of the last push marker."""
    last_commit = parse_ts(text_token(task.get('last_commit_ts')) or None)
    if not last_commit:
        return False
    last_push = parse_ts(text_token(task.get('last_push_ts')) or None)
    if not last_push:
        return True
    return last_commit > last_push


def _output_awareness(snapshot: ControlPlaneSnapshot, *, agent_id: str) -> dict[str, object]:
    return resolve_agent_awareness(
        snapshot,
        agent_id,
        action_label=f'status report for {agent_id}',
    )


def _status_warnings(
    snapshot: ControlPlaneSnapshot,
    *,
    awareness: dict[str, object],
    agent_id: str,
) -> list[str]:
    warnings = text_tokens(
        [
            *text_tokens(snapshot.coordination.get('warnings')),
            *text_tokens(awareness.get('warnings')),
            *text_tokens(snapshot.convergence.get('warnings')),
            *_execution_mode_warnings(snapshot.execution_mode),
        ]
    )
    warning = selected_agent_observation_warning(awareness, agent_id)
    if warning:
        warnings = text_tokens(
            [
                *warnings,
                warning,
            ]
        )
    return warnings


def _snapshot_with_awareness(snapshot: object, awareness: dict[str, object]) -> object:
    replace = getattr(snapshot, '_replace', None)
    if callable(replace):
        return replace(awareness=awareness)
    if has(snapshot.__class__):
        return evolve(snapshot, awareness=awareness)
    if isinstance(snapshot, dict):
        payload = dict(snapshot)
        payload['awareness'] = awareness
        return RuntimeNamespace(**payload)
    payload = dict(vars(snapshot))
    payload['awareness'] = awareness
    return RuntimeNamespace(**payload)


def _execution_mode_warnings(execution_mode: dict[str, object]) -> list[str]:
    raw = execution_mode.get('warnings')
    if not isinstance(raw, list):
        return []
    return [str(item) for item in raw if str(item).strip()]
