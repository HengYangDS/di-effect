"""Opportunity artifact schedule-health helpers.

Responsibility: Expose schedule-oriented summaries over skill discovery and refactor sync artifacts.
Usage: Call from local-first schedule orchestration surfaces to summarize artifact status.
Boundary: Compose existing repo-local artifact helpers without Temporal or CLI side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.opportunity_learning_runtime import describe_opportunity_sync_snapshot
from di_effect_tooling.repo.opportunity_learning_runtime import load_refactor_sync_summary
from di_effect_tooling.repo.opportunity_learning_runtime import load_skill_discovery_health
from di_effect_tooling.repo.opportunity_learning_runtime import load_skill_sync_summary
from di_effect_tooling.workflow.telemetry import parse_int

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_schedule_desired_jobs',
    'augment_schedule_job_metadata',
    'build_schedule_run_summary',
    'build_schedule_summary',
    'format_skill_discovery_suffix',
    'load_schedule_artifact_health',
    'skill_discovery_doctor_issues',
    'skill_sync_doctor_warnings',
]

# ============================================================================
# Public API
# ============================================================================


def load_schedule_artifact_health(root: Path) -> Dict[str, Dict[str, object]]:
    """Load schedule-facing artifact health snapshots.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, Dict[str, object]]: Artifact health snapshots.
    """
    skill_discovery = load_skill_discovery_health(root=root)
    skill_sync = describe_opportunity_sync_snapshot(load_skill_sync_summary(root=root))
    refactor_sync = describe_opportunity_sync_snapshot(load_refactor_sync_summary(root=root))
    return {
        'skill_discovery': skill_discovery,
        'skill_sync': skill_sync,
        'refactor_sync': refactor_sync,
    }


def augment_schedule_job_metadata(
    *,
    job_name: str,
    metadata: Dict[str, str],
    skill_discovery: Optional[Dict[str, object]],
    skill_sync: Optional[Dict[str, object]] = None,
    refactor_sync: Optional[Dict[str, object]] = None,
) -> Dict[str, str]:
    """Attach current artifact health to UI-relevant schedule metadata.

    Args:
        job_name (str): Temporal job name.
        metadata (Dict[str, str]): Existing job metadata.
        skill_discovery (Optional[Dict[str, object]]): Discovery health snapshot.
        skill_sync (Optional[Dict[str, object]]): Skill sync snapshot.
        refactor_sync (Optional[Dict[str, object]]): Refactor sync snapshot.

    Returns:
        Dict[str, str]: Augmented metadata.
    """
    normalized_job_name = str(job_name).strip().lower()
    if normalized_job_name not in {
        'single-agent-cycle',
        'opportunity-discovery',
        'learning-tune',
    }:
        return metadata
    snapshot = dict(skill_discovery or {})
    metadata['skill_discovery_status'] = str(snapshot.get('status') or 'unknown')
    metadata['skill_discovery_inputs_status'] = str(snapshot.get('inputs_status') or 'unknown')
    blocking_inputs = _string_list(snapshot.get('blocking_inputs'))
    degraded_inputs = _string_list(snapshot.get('degraded_inputs'))
    if str(snapshot.get('inputs_status') or '').strip().lower() == 'degraded' and (
        blocking_inputs or degraded_inputs
    ):
        metadata['skill_discovery_degraded_inputs'] = ','.join(blocking_inputs or degraded_inputs)
    warning_inputs = _string_list(snapshot.get('warning_inputs'))
    if warning_inputs:
        metadata['skill_discovery_warning_inputs'] = ','.join(warning_inputs)
    advisory_inputs = _string_list(snapshot.get('advisory_inputs'))
    if advisory_inputs:
        metadata['skill_discovery_advisory_inputs'] = ','.join(advisory_inputs)
    if normalized_job_name == 'learning-tune':
        _attach_opportunity_sync_metadata(
            metadata=metadata,
            sync_snapshot=skill_sync,
            prefix='skill_sync',
        )
        _attach_opportunity_sync_metadata(
            metadata=metadata,
            sync_snapshot=refactor_sync,
            prefix='refactor_sync',
        )
    return metadata


def build_schedule_desired_jobs(
    desired_specs: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    """Normalize desired job specs for schedule payload output.

    Args:
        desired_specs (Sequence[Dict[str, object]]): Desired schedule specs.

    Returns:
        List[Dict[str, object]]: Normalized desired jobs.
    """
    desired_jobs: List[Dict[str, object]] = []
    for spec in desired_specs:
        every_minutes = parse_int(spec.get('every_minutes')) or 0
        execution_timeout_seconds = parse_int(spec.get('execution_timeout_seconds')) or 0
        metadata = spec.get('metadata')
        temporal_contract = spec.get('temporal_contract')
        desired_jobs.append(
            {
                'job_name': str(spec.get('job_name') or '').strip(),
                'schedule_id': str(spec.get('schedule_id') or '').strip(),
                'workflow_name': str(spec.get('workflow_name') or '').strip(),
                'every_minutes': every_minutes,
                'execution_timeout_seconds': execution_timeout_seconds,
                'metadata': dict(metadata) if isinstance(metadata, dict) else {},
                'temporal_contract': dict(temporal_contract)
                if isinstance(temporal_contract, dict)
                else {},
            }
        )
    return desired_jobs


def build_schedule_run_summary(
    *,
    action: object,
    exit_code: object,
    summary: object,
) -> str:
    """Render the terminal-friendly one-line schedule summary.

    Args:
        action (object): Schedule action token.
        exit_code (object): Command exit code.
        summary (object): Schedule summary payload.

    Returns:
        str: Rendered CLI summary line.
    """
    normalized = dict(summary or {}) if isinstance(summary, dict) else {}
    rendered = (
        'Temporal schedules action={0} exit_code={1} expected={2} present={3} active={4} '
        'healthy={5} skill_discovery={6}/{7} skill_sync={8}/{9} refactor_sync={10}/{11}'
    ).format(
        action,
        exit_code,
        normalized.get('expected_count', 0),
        normalized.get('present_count', 0),
        normalized.get('active_count', 0),
        'yes' if bool(normalized.get('healthy')) else 'no',
        normalized.get('skill_discovery_status', 'unknown'),
        normalized.get('skill_discovery_inputs_status', 'unknown'),
        normalized.get('skill_sync_status', 'unknown'),
        normalized.get('skill_sync_open_skips', '0(none)'),
        normalized.get('refactor_sync_status', 'unknown'),
        normalized.get('refactor_sync_top_skip', 'none'),
    )
    warning_ids = normalized.get('warning_ids')
    if isinstance(warning_ids, list):
        rendered_warning_ids = [str(item).strip() for item in warning_ids if str(item).strip()]
        if rendered_warning_ids:
            rendered += ' warnings={0}'.format(','.join(rendered_warning_ids))
    return rendered


def build_schedule_summary(
    *,
    records: Sequence[Dict[str, object]],
    extra_present: Sequence[str],
    warnings: Sequence[str],
    issues: Sequence[str],
    errors: Sequence[str],
    skill_discovery: Optional[Dict[str, object]],
    skill_sync: Optional[Dict[str, object]],
    refactor_sync: Optional[Dict[str, object]],
) -> Dict[str, object]:
    """Build the schedule status summary used by payloads and CLI reporting.

    Args:
        records (Sequence[Dict[str, object]]): Schedule status rows.
        extra_present (Sequence[str]): Unexpected managed schedule ids.
        warnings (Sequence[str]): Collected warning identifiers.
        issues (Sequence[str]): Collected issue identifiers.
        errors (Sequence[str]): Collected error messages.
        skill_discovery (Optional[Dict[str, object]]): Discovery health snapshot.
        skill_sync (Optional[Dict[str, object]]): Skill sync snapshot.
        refactor_sync (Optional[Dict[str, object]]): Refactor sync snapshot.

    Returns:
        Dict[str, object]: Summary payload for reports and CLI output.
    """
    rows = list(records)
    present_rows = [row for row in rows if bool(row.get('present'))]
    missing = [row['schedule_id'] for row in rows if not bool(row.get('present'))]
    paused = [row['schedule_id'] for row in rows if bool(row.get('paused'))]
    summary = {
        'expected_count': len(rows),
        'present_count': len(present_rows),
        'active_count': len([row for row in present_rows if not bool(row.get('paused'))]),
        'missing_schedule_ids': missing,
        'paused_schedule_ids': paused,
        'extra_present_schedule_ids': list(extra_present),
        'running': bool(present_rows),
    }
    summary.update(
        _build_schedule_artifact_summary(
            skill_discovery=skill_discovery,
            skill_sync=skill_sync,
            refactor_sync=refactor_sync,
            missing_count=len(missing),
            paused_count=len(paused),
            warnings=warnings,
            issues=issues,
            errors=errors,
        )
    )
    return summary


def skill_discovery_doctor_issues(skill_discovery: Dict[str, object]) -> List[str]:
    """Return doctor issues derived from skill discovery artifact health.

    Args:
        skill_discovery (Dict[str, object]): Discovery health snapshot.

    Returns:
        List[str]: Derived issue identifiers.
    """
    if not bool(skill_discovery.get('report_present')):
        return ['skill_discovery_report_missing']
    if str(skill_discovery.get('inputs_status') or '').strip().lower() == 'degraded':
        return ['skill_discovery_inputs_degraded']
    return []


def skill_sync_doctor_warnings(skill_sync: Dict[str, object]) -> List[str]:
    """Return doctor warnings derived from skill sync artifact health.

    Args:
        skill_sync (Dict[str, object]): Skill sync snapshot.

    Returns:
        List[str]: Derived warning identifiers.
    """
    if str(skill_sync.get('report_status') or '').strip().lower() == 'missing':
        return []
    unknown_open_skip_count = parse_int(skill_sync.get('unknown_open_skip_count')) or 0
    if unknown_open_skip_count > 0:
        return ['skill_sync_unknown_open_skips_present']
    return []


def format_skill_discovery_suffix(raw: object) -> str:
    """Render compact skill discovery status for terminal summaries.

    Args:
        raw (object): Candidate discovery health snapshot.

    Returns:
        str: Compact suffix, or an empty string.
    """
    if not isinstance(raw, dict):
        return ''
    status = str(raw.get('status') or '').strip() or 'unknown'
    inputs_status = str(raw.get('inputs_status') or '').strip() or 'unknown'
    return ' skill_discovery={0}/{1}'.format(status, inputs_status)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_schedule_artifact_summary(
    *,
    skill_discovery: Optional[Dict[str, object]],
    skill_sync: Optional[Dict[str, object]],
    refactor_sync: Optional[Dict[str, object]],
    missing_count: int,
    paused_count: int,
    warnings: Sequence[str],
    issues: Sequence[str],
    errors: Sequence[str],
) -> Dict[str, object]:
    """Build summary fields describing artifact and schedule health.

    Args:
        skill_discovery (Optional[Dict[str, object]]): Discovery health snapshot.
        skill_sync (Optional[Dict[str, object]]): Skill sync snapshot.
        refactor_sync (Optional[Dict[str, object]]): Refactor sync snapshot.
        missing_count (int): Missing schedule count.
        paused_count (int): Paused schedule count.
        warnings (Sequence[str]): Collected warnings.
        issues (Sequence[str]): Collected issues.
        errors (Sequence[str]): Collected errors.

    Returns:
        Dict[str, object]: Summary fields to merge into payload output.
    """
    schedule_healthy = int(missing_count or 0) == 0 and int(paused_count or 0) == 0
    overall_healthy = schedule_healthy and not issues and not errors
    warning_ids = [str(item).strip() for item in warnings if str(item).strip()]
    return {
        'schedule_healthy': schedule_healthy,
        'healthy': overall_healthy,
        'warning_count': len(warning_ids),
        'warning_ids': warning_ids,
        'skill_discovery_status': str((skill_discovery or {}).get('status') or 'unknown'),
        'skill_discovery_inputs_status': str(
            (skill_discovery or {}).get('inputs_status') or 'unknown'
        ),
        'skill_sync_status': str((skill_sync or {}).get('report_status') or 'unknown'),
        'skill_sync_age_minutes': str((skill_sync or {}).get('age_minutes') or 'none'),
        'skill_sync_open_skips': str((skill_sync or {}).get('open_skips') or '0(none)'),
        'skill_sync_top_skip': str((skill_sync or {}).get('top_skip') or 'none'),
        'refactor_sync_status': str((refactor_sync or {}).get('report_status') or 'unknown'),
        'refactor_sync_age_minutes': str((refactor_sync or {}).get('age_minutes') or 'none'),
        'refactor_sync_top_skip': str((refactor_sync or {}).get('top_skip') or 'none'),
        'artifact_health': {
            'skill_discovery': dict(skill_discovery or {}),
            'skill_sync': dict(skill_sync or {}),
            'refactor_sync': dict(refactor_sync or {}),
        },
    }


def _skill_sync_doctor_issues(_skill_sync: Dict[str, object]) -> List[str]:
    """Return blocking doctor issues derived from skill sync artifact health.

    Args:
        _skill_sync (Dict[str, object]): Skill sync snapshot.

    Returns:
        List[str]: Derived issue identifiers.
    """
    return []


def _attach_opportunity_sync_metadata(
    *,
    metadata: Dict[str, str],
    sync_snapshot: Optional[Dict[str, object]],
    prefix: str,
) -> None:
    """Attach latest-known opportunity sync snapshot to learning-tune metadata.

    Args:
        metadata (Dict[str, str]): Mutable metadata payload.
        sync_snapshot (Optional[Dict[str, object]]): Opportunity sync snapshot.
        prefix (str): Metadata field prefix.
    """
    snapshot = dict(sync_snapshot or {})
    report_status = str(snapshot.get('report_status') or 'unknown').strip() or 'unknown'
    metadata['{0}_status'.format(prefix)] = report_status
    age_minutes = str(snapshot.get('age_minutes') or '').strip()
    if age_minutes and age_minutes.lower() != 'none':
        metadata['{0}_age_minutes'.format(prefix)] = age_minutes
    if report_status == 'missing':
        return
    provider = str(snapshot.get('provider') or '').strip()
    if provider and provider != 'unknown':
        metadata['{0}_provider'.format(prefix)] = provider
    execution_mode = str(snapshot.get('execution_mode') or '').strip() or 'unknown'
    apply_mode = str(snapshot.get('apply_mode') or '').strip() or 'unknown'
    metadata['{0}_mode'.format(prefix)] = '{0}/{1}'.format(execution_mode, apply_mode)
    metadata['{0}_planned'.format(prefix)] = str(snapshot.get('planned') or '0')
    metadata['{0}_refreshed'.format(prefix)] = str(snapshot.get('refreshed') or '0')
    metadata['{0}_preview_actions'.format(prefix)] = str(snapshot.get('preview_actions') or '0')
    for key in ('open_skips', 'capacity_skips', 'converged_skips', 'business_skips'):
        value = str(snapshot.get(key) or '').strip()
        if value and value != '0(none)':
            metadata['{0}_{1}'.format(prefix, key)] = value
    top_skip = str(snapshot.get('top_skip') or '').strip()
    if top_skip and top_skip != 'none':
        metadata['{0}_top_skip'.format(prefix)] = top_skip


def _string_list(raw: object) -> List[str]:
    """Normalize one candidate string list.

    Args:
        raw (object): Candidate list value.

    Returns:
        List[str]: Normalized non-empty string items.
    """
    if not isinstance(raw, list):
        return []
    return [str(item).strip() for item in raw if str(item).strip()]
