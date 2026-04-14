"""Control-plane board rendering.

Responsibility: Render the control-plane board view from tasks, claims, and heartbeats.
Usage: Call sync_board() to regenerate board.md.
Boundary: Writes only the board file; no other state mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import cast

from di_effect_cli.agents.core.constants import STALE_HEARTBEAT_THRESHOLD_SECONDS
from di_effect_cli.agents.core.constants import STATUS_LABELS
from di_effect_cli.agents.core.constants import STATUS_ORDER
from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.core.time import parse_ts
from di_effect_cli.agents.io.paths import get_paths
from di_effect_cli.agents.state.claims import load_claims
from di_effect_cli.agents.state.continuity import load_task_transition_capsule
from di_effect_cli.agents.state.coordination import build_coordination_state
from di_effect_cli.agents.state.events import load_events
from di_effect_cli.agents.state.execution_mode import build_execution_mode
from di_effect_cli.agents.state.executions import current_execution_for_task
from di_effect_cli.agents.state.executions import load_executions
from di_effect_cli.agents.state.presence import load_agent_heartbeats
from di_effect_cli.agents.state.projection import STATE_PROJECTION_ORDER
from di_effect_cli.agents.state.projection import build_state_projection
from di_effect_cli.agents.state.projection import state_projection_counts
from di_effect_cli.agents.state.tasks import build_state
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_snapshot
from di_effect_contracts.repo.transition_capsule import transition_capsule_has_handoff
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'sync_board',
]

# ============================================================================
# Types and Constants
# ============================================================================

MISSING_FIELD_PREVIEW_LIMIT = 3

# ============================================================================
# Public API
# ============================================================================


def sync_board() -> None:
    """Regenerate the control-plane board view on disk.

    Notes:
        Writes the board snapshot to the control-plane board file.
    """
    events = load_events()
    tasks, notes = build_state(events)
    execution_mode = build_execution_mode(local_task_count=len(tasks))
    claims = load_claims()
    executions = load_executions()
    coordination = build_coordination_state(tasks, claims)
    projection = build_state_projection(tasks, claims, events)
    projection_counts = state_projection_counts(projection)
    paths = get_paths()
    lines: List[str] = []
    lines.append('# Agent Board (control-plane)')
    lines.append('Last updated: {0} UTC'.format(now_ts().replace('Z', '')))
    lines.append('Execution mode: {0}'.format(execution_mode.get('summary') or 'unknown'))
    provider_status = execution_mode.get('provider_status')
    provider_status_dict = cast(
        Dict[str, Any], provider_status if isinstance(provider_status, dict) else {}
    )
    lines.append(
        'Authority provider: {0} (locked={1}, ready={2})'.format(
            execution_mode.get('authority_plane') or 'unknown',
            'yes' if provider_status_dict.get('control_plane_locked') else 'no',
            'yes' if provider_status_dict.get('ready') else 'no',
        )
    )
    execution_warnings = _execution_mode_warnings(execution_mode)
    if execution_warnings:
        lines.append('Execution warnings: {0}'.format('; '.join(execution_warnings)))
    projection_summary = ', '.join(
        ['{0}={1}'.format(state, projection_counts[state]) for state in STATE_PROJECTION_ORDER]
    )
    lines.append('State projection: {0}'.format(projection_summary))

    # Standardized Heartbeats & Agent Health
    heartbeats = load_agent_heartbeats()
    if heartbeats:
        lines.append('')
        lines.append('## Active Agents')
        for hb in heartbeats:
            age = hb.get('age_seconds', 0)
            status = 'active'
            if age > STALE_HEARTBEAT_THRESHOLD_SECONDS:
                status = 'stale (age={0}s)'.format(age)

            lines.append(
                '- **{0}** [pid={1}, {2}]: status={3}, kind={4}'.format(
                    hb.get('agent_id', 'unknown'),
                    hb.get('pid', '-'),
                    hb.get('stage', 'unknown'),
                    status,
                    hb.get('kind', 'legacy'),
                )
            )

    for status in STATUS_ORDER:
        lines.append('')
        lines.append('## {0}'.format(STATUS_LABELS[status]))
        bucket = [task for task in tasks.values() if task.get('status') == status]
        bucket.sort(key=lambda item: str(item.get('id', '')))
        if not bucket:
            lines.append('- (empty)')
            continue
        for task in bucket:
            claim = claims.get(task['id'])
            lines.append(
                _render_task_line(
                    task,
                    claim,
                    projection.get(task['id']),
                    coordination['tasks'].get(task['id']),
                    execution=current_execution_for_task(task['id'], executions=executions),
                    root=paths.root,
                    handoffs_dir=paths.handoffs_dir,
                )
            )
    untracked = [claim for task_id, claim in claims.items() if task_id not in tasks]
    lines.append('')
    lines.append('## Agents')
    lines.extend(_render_agents())
    lines.append('')
    lines.append('## Notes')
    if untracked:
        lines.append(
            '- Untracked claims detected: {0}'.format(
                ', '.join(sorted([c['task_id'] for c in untracked]))
            )
        )
    lines.extend(_render_notes(notes))
    write_text(paths.board_file, '\n'.join(lines) + '\n', encoding='utf-8', newline='\n')


# ============================================================================
# Private Helpers
# ============================================================================


def _render_task_line(  # noqa: C901, PLR0912, PLR0915
    task: Dict,
    claim: Optional[Dict],
    projected: Optional[Dict],
    coordination: Optional[Dict],
    execution: Optional[Dict],
    root,
    handoffs_dir,
) -> str:
    meta: List[str] = []
    kernel_metadata = normalize_task_kernel_metadata_snapshot(task)
    transition_capsule = load_task_transition_capsule(
        task,
        root=root,
        handoffs_dir=handoffs_dir,
        execution=execution,
    )
    if claim:
        meta.append('agent: {0}'.format(claim['agent']))
        meta.append('claim: {0}'.format('stale' if claim['stale'] else 'active'))
    elif task.get('status') == 'now':
        meta.append('claim: none')
    if task.get('scope'):
        meta.append('scope: {0}'.format(task['scope']))
    if task.get('task_branch'):
        meta.append('task-branch: {0}'.format(task['task_branch']))
    if task.get('depends_on_task_ids'):
        meta.append('depends-on: {0}'.format(_preview(task['depends_on_task_ids'])))
    if task.get('context_refs'):
        meta.append('context: {0}'.format(_preview(task['context_refs'])))
    if task.get('responsible_agent_id'):
        meta.append('responsible-agent: {0}'.format(task['responsible_agent_id']))
    if task.get('commit_type'):
        meta.append('type: {0}'.format(task['commit_type']))
    if task.get('priority'):
        meta.append('priority: {0}'.format(task['priority']))
    if kernel_metadata.get('recommended_lane'):
        meta.append('lane: {0}'.format(kernel_metadata['recommended_lane']))
    if bool(kernel_metadata.get('kernel_compaction_frontload', False)):
        meta.append('kernel: frontload')
    elif bool(kernel_metadata.get('compaction_required', False)):
        meta.append('kernel: required')
    subject_ids = list(cast(Iterable[Any], kernel_metadata.get('subject_ids') or []))
    if subject_ids:
        meta.append('subjects: {0}'.format(_preview(subject_ids)))
    reuse_decisions = list(
        cast(Iterable[Any], kernel_metadata.get('transition_reuse_decisions') or [])
    )
    if reuse_decisions:
        meta.append('reuse: {0}'.format(_preview(reuse_decisions)))
    if task.get('status') == 'blocked' and task.get('reason'):
        meta.append('reason: {0}'.format(task['reason']))
    shared_files = task.get('shared_files') or []
    if shared_files:
        meta.append('shared: {0}'.format(_preview(shared_files)))
    if task.get('shared_file_owner_task_id'):
        meta.append('shared-file-owner-task: {0}'.format(task['shared_file_owner_task_id']))
    if task.get('commit_cadence_minutes'):
        meta.append('commit-cadence: {0}m'.format(task['commit_cadence_minutes']))
    if transition_capsule_has_handoff(
        {
            'handoff_json_ref': task.get('handoff_json_ref') or '',
            'transition_capsule': transition_capsule,
        }
    ):
        meta.append('handoff: ready')
        next_action = str(transition_capsule.get('next_action') or '').strip()
        if next_action:
            meta.append('next: {0}'.format(_preview_text(next_action)))
        execution_disposition = str(transition_capsule.get('execution_disposition') or '').strip()
        if execution_disposition:
            meta.append('execution: {0}'.format(execution_disposition))
    if _push_pending(task):
        meta.append('push: pending')
    if projected and projected.get('state'):
        meta.append('projection: {0}'.format(projected['state']))
        missing_fields = projected.get('missing_fields') or []
        if projected.get('state') == 'intake' and missing_fields:
            preview = '/'.join([str(item) for item in missing_fields[:MISSING_FIELD_PREVIEW_LIMIT]])
            if len(missing_fields) > MISSING_FIELD_PREVIEW_LIMIT:
                preview = '{0}/...'.format(preview)
            meta.append('missing: {0}'.format(preview))
        blocked_dependencies = projected.get('blocked_dependencies') or []
        if blocked_dependencies:
            meta.append('deps-blocked: {0}'.format(_preview(blocked_dependencies)))
    if coordination:
        if coordination.get('checkout_root'):
            meta.append(
                'checkout: {0}'.format(
                    _checkout_summary(
                        coordination.get('checkout_kind'),
                        coordination.get('checkout_root'),
                        coordination.get('checkout_branch'),
                    )
                )
            )
        if coordination.get('branch_mismatch'):
            meta.append('checkout-branch: mismatch')
        if coordination.get('checkout_conflict_task_ids'):
            meta.append('checkout: shared')
        if coordination.get('blocked_overlap_files'):
            meta.append('overlap: blocked')
        if coordination.get('invalid_shared_ownership_files'):
            meta.append('shared-ownership: invalid')
        if coordination.get('owned_shared_files'):
            meta.append('shared-role: owner')
        if coordination.get('non_owned_shared_files'):
            meta.append('shared-role: observer')
    files = task.get('files') or []
    if files:
        meta.append('files: {0}'.format(', '.join(files)))
    line = '- [{0}] {1}'.format(task['id'], task['title'])
    if meta:
        line += ' ({0})'.format(', '.join(meta))
    return line


def _render_notes(notes: List[Dict]) -> List[str]:
    if not notes:
        return ['- (empty)']
    tail = notes[-5:]
    lines: List[str] = []
    for note in tail:
        ts = note.get('ts') or ''
        agent = note.get('agent') or 'unknown'
        task_id = note.get('task_id')
        message = note.get('message') or ''
        kind = str(note.get('kind') or '').strip()
        refs = list(cast(Iterable[Any], note.get('refs') or []))
        related_task_ids = list(cast(Iterable[Any], note.get('related_task_ids') or []))
        prefix = '[{0}] '.format(task_id) if task_id else ''
        suffix: List[str] = []
        if kind and kind != 'note':
            suffix.append('kind={0}'.format(kind))
        if related_task_ids:
            suffix.append('related={0}'.format(', '.join([str(item) for item in related_task_ids])))
        if refs:
            suffix.append('refs={0}'.format(', '.join([str(item) for item in refs])))
        line = '- {0} {1} {2}{3}'.format(ts, agent, prefix, message).strip()
        if suffix:
            line += ' ({0})'.format('; '.join(suffix))
        lines.append(line)
    return lines


def _preview_text(value: str, limit: int = 48) -> str:
    """Return a compact single-line preview for board metadata.

    Args:
        value (str): Raw text value to preview.
        limit (int): Character limit before truncation.

    Returns:
        str: Compact single-line preview string.
    """
    token = ' '.join(str(value or '').strip().split())
    if len(token) <= limit:
        return token
    return '{0}...'.format(token[: limit - 3].rstrip())


def _execution_mode_warnings(execution_mode: Dict[str, object]) -> List[str]:
    """Return normalized execution-mode warning strings.

    Args:
        execution_mode (Dict[str, object]): Execution-mode payload.

    Returns:
        List[str]: Stable warning lines.
    """
    raw = execution_mode.get('warnings')
    if not isinstance(raw, list):
        return []
    return [str(item) for item in raw if str(item).strip()]


def _render_agents() -> List[str]:  # noqa: C901
    heartbeats = load_agent_heartbeats()
    if not heartbeats:
        return ['- (empty)']
    lines: List[str] = []
    for heartbeat in heartbeats:
        agent_id = heartbeat.get('agent_id') or 'unknown'
        meta: List[str] = []
        provider = heartbeat.get('provider')
        if provider:
            meta.append('provider: {0}'.format(provider))
        model = heartbeat.get('model')
        if model:
            meta.append('model: {0}'.format(model))
        capabilities = heartbeat.get('capabilities')
        if capabilities:
            meta.append('caps: {0}'.format(capabilities))
        checkout_root = heartbeat.get('checkout_root') or heartbeat.get('worktree_root')
        checkout_branch = heartbeat.get('checkout_branch') or heartbeat.get('branch')
        checkout_kind = heartbeat.get('checkout_kind') or heartbeat.get('checkout_role')
        if checkout_root:
            meta.append(
                'checkout: {0}'.format(
                    _checkout_summary(checkout_kind, checkout_root, checkout_branch)
                )
            )
        age_seconds = heartbeat.get('age_seconds')
        if isinstance(age_seconds, int):
            meta.append('age: {0}m'.format(max(0, int(age_seconds / 60))))
        host = heartbeat.get('host')
        if host:
            meta.append('host: {0}'.format(host))
        pid = heartbeat.get('pid')
        if pid:
            meta.append('pid: {0}'.format(pid))
        line = '- {0}'.format(agent_id)
        if meta:
            line += ' ({0})'.format(', '.join(meta))
        lines.append(line)
    return lines


def _preview(items: List[str], *, limit: int = 3) -> str:
    preview = ', '.join(items[:limit])
    if len(items) > limit:
        preview = '{0}, ...'.format(preview)
    return preview


def _checkout_summary(kind: object, root: object, branch: object) -> str:
    root_token = str(root or '').replace('\\', '/').rstrip('/')
    root_name = root_token.rsplit('/', 1)[-1] if root_token else ''
    kind_token = str(kind or '').strip()
    branch_token = str(branch or '').strip()
    summary = root_name or root_token or '?'
    if kind_token:
        summary = '{0}:{1}'.format(kind_token, summary)
    if branch_token:
        summary = '{0}@{1}'.format(summary, branch_token)
    return summary


def _push_pending(task: Dict) -> bool:
    last_commit = parse_ts(task.get('last_commit_ts'))
    if not last_commit:
        return False
    last_push = parse_ts(task.get('last_push_ts'))
    if not last_push:
        return True
    return last_commit > last_push
