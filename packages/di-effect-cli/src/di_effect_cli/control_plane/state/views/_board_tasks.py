"""Board task-rendering helpers.

Responsibility: render task buckets and task metadata fragments for the control-plane board.
Usage: imported by `board.py` so the public board surface stays focused on top-level orchestration.
Boundary: private task presentation only; board synchronization and coordination sections stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.core.constants import STATUS_LABELS
from di_effect_cli.control_plane.core.constants import STATUS_ORDER
from di_effect_cli.control_plane.core.text import preview_text
from di_effect_cli.control_plane.core.text import preview_tokens
from di_effect_cli.control_plane.core.time import parse_ts
from di_effect_cli.control_plane.state.analysis.closeout.plan import closeout_plan_summary_lines
from di_effect_cli.control_plane.state.analysis.closeout.plan import (
    resolve_task_closeout_plan_sources,
)
from di_effect_cli.control_plane.state.analysis.execution.continuity import TaskContinuitySnapshot
from di_effect_cli.control_plane.state.analysis.execution.continuity import (
    resolve_task_continuity_snapshot,
)
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_snapshot
from di_effect_core.normalize.tokens.sequences.text import text_tokens

# ============================================================================
# Types and Constants
# ============================================================================

MISSING_FIELD_PREVIEW_LIMIT = 3

# ============================================================================
# Private Helpers
# ============================================================================


def _status_section_lines(snapshot: DynamicValue) -> List[str]:
    """Return all per-status task bucket lines."""
    tasks = snapshot.tasks
    lines: List[str] = []
    for status in STATUS_ORDER:
        lines.extend(_task_bucket_lines(snapshot, status=status, tasks=tasks))
    return lines


def _task_bucket_lines(
    snapshot: DynamicValue,
    *,
    status: str,
    tasks: Dict[str, Dict],
) -> List[str]:
    """Return one per-status task bucket."""
    bucket = [task for task in tasks.values() if task.get('status') == status]
    bucket.sort(key=lambda item: str(item.get('id', '')))
    lines = ['', f'## {STATUS_LABELS[status]}']
    if not bucket:
        lines.append('- (empty)')
        return lines
    for task in bucket:
        task_id = str(task.get('id') or '')
        lines.append(
            _render_task_line(
                task,
                snapshot.leases.get(task_id),
                snapshot.projection.get(task_id),
                snapshot.coordination['tasks'].get(task_id),
                execution=snapshot.task_executions.get(task_id),
                root=snapshot.paths.root,
                handoffs_dir=snapshot.paths.handoffs_dir,
            )
        )
    return lines


def _task_core_meta(
    task: Dict,
    lease: Optional[Dict],
    *,
    root: Path,
    handoffs_dir: Optional[Path],
    execution: Optional[Dict],
) -> Tuple[List[str], Dict[str, object], object]:
    """Return task core metadata fragments, kernel metadata, and continuity snapshot."""
    kernel_metadata = normalize_task_kernel_metadata_snapshot(task)
    continuity = resolve_task_continuity_snapshot(
        task,
        root=root,
        handoffs_dir=handoffs_dir,
        execution=execution,
    )
    closeout_plan = resolve_task_closeout_plan_sources(
        task,
        task_id=str(task.get('id') or '').strip(),
        lease=lease,
        execution=execution,
        root=root,
        handoffs_dir=handoffs_dir,
        continuity=continuity,
    )
    meta = _base_task_meta(task, lease, kernel_metadata=kernel_metadata)
    meta.extend(
        _continuity_meta(
            task,
            continuity,
            closeout_plan=closeout_plan,
        )
    )
    return meta, kernel_metadata, continuity


def _base_task_meta(
    task: Dict,
    lease: Optional[Dict],
    *,
    kernel_metadata: Dict[str, object],
) -> List[str]:
    """Return stable task metadata fragments independent of projections."""
    meta = _task_identity_meta(task, lease)
    meta.extend(_task_kernel_meta_fragments(kernel_metadata))
    meta.extend(_task_sharing_meta(task))
    return meta


def _task_identity_meta(task: Dict, lease: Optional[Dict]) -> List[str]:
    """Return base identity and ownership metadata fragments for one task."""
    meta = _task_lease_meta(task, lease)
    if task.get('scope'):
        meta.append('scope: {}'.format(task['scope']))
    if task.get('task_branch'):
        meta.append('task-branch: {}'.format(task['task_branch']))
    if task.get('depends_on_task_ids'):
        meta.append(
            'depends-on: {}'.format(
                preview_tokens(task['depends_on_task_ids'], overflow='ellipsis')
            )
        )
    if task.get('context_refs'):
        meta.append('context: {}'.format(preview_tokens(task['context_refs'], overflow='ellipsis')))
    if task.get('responsible_agent_id'):
        meta.append('responsible-agent: {}'.format(task['responsible_agent_id']))
    if task.get('commit_type'):
        meta.append('type: {}'.format(task['commit_type']))
    if task.get('priority'):
        meta.append('priority: {}'.format(task['priority']))
    if task.get('status') == 'blocked' and task.get('reason'):
        meta.append('reason: {}'.format(task['reason']))
    return meta


def _task_lease_meta(task: Dict, lease: Optional[Dict]) -> List[str]:
    """Return lease metadata fragments for one task."""
    if lease:
        return [
            'agent: {}'.format(lease['agent']),
            'lease: {}'.format('stale' if lease['stale'] else 'active'),
        ]
    if task.get('status') == 'now':
        return ['lease: none']
    return []


def _task_kernel_meta_fragments(kernel_metadata: Dict[str, object]) -> List[str]:
    """Return kernel-metadata fragments for one task."""
    meta: List[str] = []
    if kernel_metadata.get('recommended_lane'):
        meta.append('lane: {}'.format(kernel_metadata['recommended_lane']))
    if bool(kernel_metadata.get('kernel_compaction_frontload', False)):
        meta.append('kernel: frontload')
    elif bool(kernel_metadata.get('compaction_required', False)):
        meta.append('kernel: required')
    subject_ids = text_tokens(kernel_metadata.get('subject_ids'))
    if subject_ids:
        meta.append(f'subjects: {preview_tokens(subject_ids, overflow="ellipsis")}')
    reuse_decisions = text_tokens(kernel_metadata.get('transition_reuse_decisions'))
    if reuse_decisions:
        meta.append(f'reuse: {preview_tokens(reuse_decisions, overflow="ellipsis")}')
    return meta


def _task_sharing_meta(task: Dict) -> List[str]:
    """Return sharing and cadence metadata fragments for one task."""
    meta: List[str] = []
    if task.get('shared_files'):
        meta.append('shared: {}'.format(preview_tokens(task['shared_files'], overflow='ellipsis')))
    if task.get('shared_file_owner_task_id'):
        meta.append('shared-file-owner-task: {}'.format(task['shared_file_owner_task_id']))
    if task.get('commit_cadence_minutes'):
        meta.append('commit-cadence: {}m'.format(task['commit_cadence_minutes']))
    return meta


def _continuity_meta(
    task: Dict,
    continuity: TaskContinuitySnapshot,
    *,
    closeout_plan: Optional[Dict[str, object]] = None,
) -> List[str]:
    """Return continuity-derived task metadata fragments."""
    meta: List[str] = []
    transition_capsule = continuity.transition_capsule
    resolved_closeout_plan = closeout_plan if isinstance(closeout_plan, dict) else {}
    if bool(resolved_closeout_plan.get('handoff_ready')):
        meta.append('handoff: ready')
    execution_disposition = str(transition_capsule.get('execution_disposition') or '').strip()
    if execution_disposition:
        meta.append(f'execution: {execution_disposition}')
    if resolved_closeout_plan:
        meta.extend(_closeout_plan_meta(resolved_closeout_plan))
    if _push_pending(task):
        meta.append('push: pending')
    return meta


def _closeout_plan_meta(closeout_plan: Dict[str, object]) -> List[str]:
    """Return compact board metadata fragments from one canonical closeout plan."""
    meta: List[str] = []
    for line in closeout_plan_summary_lines(closeout_plan):
        label, separator, value = line.partition(': ')
        if not separator or not value:
            meta.append(preview_text(line, limit=72))
            continue
        meta.append(f'{label}: {preview_text(value, limit=72)}')
    return meta


def _task_projection_meta(projected: Optional[Dict]) -> List[str]:
    """Return projection-derived task metadata fragments."""
    meta: List[str] = []
    if not projected:
        return meta
    if projected.get('state'):
        meta.append('projection: {}'.format(projected['state']))
        missing_fields = projected.get('missing_fields') or []
        if projected.get('state') == 'intake' and missing_fields:
            preview = '/'.join([str(item) for item in missing_fields[:MISSING_FIELD_PREVIEW_LIMIT]])
            if len(missing_fields) > MISSING_FIELD_PREVIEW_LIMIT:
                preview = f'{preview}/...'
            meta.append(f'missing: {preview}')
        blocked_dependencies = projected.get('blocked_dependencies') or []
        if blocked_dependencies:
            meta.append(
                f'deps-blocked: {preview_tokens(blocked_dependencies, overflow="ellipsis")}'
            )
    return meta


def _task_coordination_meta(coordination: Optional[Dict]) -> List[str]:
    """Return coordination-derived task metadata fragments."""
    meta: List[str] = []
    if not coordination:
        return meta
    if coordination.get('checkout_root'):
        meta.append(
            'checkout: {}'.format(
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
    return meta


def _render_task_line(
    task: Dict,
    lease: Optional[Dict],
    projected: Optional[Dict],
    coordination: Optional[Dict],
    execution: Optional[Dict],
    root: Path,
    handoffs_dir: Optional[Path],
) -> str:
    """Render one task row for the board."""
    meta, _kernel_metadata, _continuity = _task_core_meta(
        task,
        lease,
        root=root,
        handoffs_dir=handoffs_dir,
        execution=execution,
    )
    meta.extend(_task_projection_meta(projected))
    meta.extend(_task_coordination_meta(coordination))
    files = task.get('files') or []
    if files:
        meta.append('files: {}'.format(preview_tokens(files, limit=5, overflow='count')))
    line = '- [{}] {}'.format(task['id'], task['title'])
    if meta:
        line += ' ({})'.format(', '.join(meta))
    return line


def _checkout_summary(kind: object, root: object, branch: object) -> str:
    """Return one compact checkout summary token."""
    root_token = str(root or '').replace('\\', '/').rstrip('/')
    root_name = root_token.rsplit('/', 1)[-1] if root_token else ''
    kind_token = str(kind or '').strip()
    branch_token = str(branch or '').strip()
    summary = root_name or root_token or '?'
    if kind_token:
        summary = f'{kind_token}:{summary}'
    if branch_token:
        summary = f'{summary}@{branch_token}'
    return summary


def _push_pending(task: Dict) -> bool:
    """Return whether the task has an unpushed commit timestamp."""
    last_commit = parse_ts(task.get('last_commit_ts'))
    if not last_commit:
        return False
    last_push = parse_ts(task.get('last_push_ts'))
    if not last_push:
        return True
    return last_commit > last_push
