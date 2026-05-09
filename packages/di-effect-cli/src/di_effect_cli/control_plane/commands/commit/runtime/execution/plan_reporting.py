"""Commit plan report emission."""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Mapping

from di_effect_cli.control_plane.commands.commit.runtime.models.context import CommitContext
from di_effect_cli.control_plane.commands.commit.runtime.models.plan import LockedCommitPlan
from di_effect_compat.typing.dynamic import DynamicValue

# ============================================================================
# Public API
# ============================================================================


def emit_commit_plan(
    *,
    deps: Mapping[str, DynamicValue],
    context: CommitContext,
    locked_plan: LockedCommitPlan,
) -> int:
    """Emit the dry-run commit plan in JSON or human report form."""
    if context.args.json:
        if context.args.error_only:
            return 0
        payload = dict(context.json_context)
        payload.update(
            {
                'ok': True,
                'plan': True,
                'files': locked_plan.plan_data['candidates'],
                'total_lines': locked_plan.plan_data['total_lines'],
                'branch': locked_plan.branch_name,
                'message': {
                    'subject': context.subject,
                    'body': context.body,
                },
                'push': bool(context.config.get('push')) and not locked_plan.push_deferred_reason,
                'push_deferred_reason': locked_plan.push_deferred_reason,
            }
        )
        deps['emit_json'](payload, json_lines=context.args.json_lines)
        return 0
    if context.args.quiet:
        return 0
    sections = _commit_plan_sections(
        deps=deps,
        task_id=context.task_id,
        candidates=locked_plan.plan_data['candidates'],
        total_lines=locked_plan.plan_data['total_lines'],
        branch_name=locked_plan.branch_name,
        subject=context.subject,
        body=context.body,
        push=bool(context.config.get('push')) and not locked_plan.push_deferred_reason,
        push_reason=locked_plan.push_deferred_reason,
    )
    deps['emit_report'](
        deps['render_report_payload']('Commit Plan', sections),
        report_type='commit_plan',
        report_title='Commit Plan',
        report_sections=sections,
    )
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _commit_plan_sections(
    *,
    deps: Mapping[str, DynamicValue],
    task_id: str,
    candidates: List[str],
    total_lines: int,
    branch_name: object,
    subject: str,
    body: str,
    push: object,
    push_reason: str,
) -> List[dict]:
    """Return the rendered commit-plan report sections."""
    summary_rows = [
        ('Task', task_id),
        ('Files', len(candidates)),
        ('Lines', total_lines),
        ('Branch', branch_name or '-'),
        ('Push', push),
    ]
    if push_reason:
        summary_rows.append(('Push Gate', push_reason))
    return [
        deps['section_payload'](
            'Summary',
            rows=summary_rows,
        ),
        deps['section_payload']('Files', bullets=candidates or ['(none)']),
        deps['section_payload'](
            'Commit Message',
            rows=[('Subject', subject)],
            body=[body.replace('\n', '; ')] if body else [],
        ),
    ]
