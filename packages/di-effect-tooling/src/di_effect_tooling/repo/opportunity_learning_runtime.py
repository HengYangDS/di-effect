"""Opportunity-learning runtime helpers.

Responsibility: Expose reusable bundle commands and artifact summaries for skill/refactor opportunity learning surfaces.
Usage: Call bundle/report helpers from local-first maintenance and schedule entrypoints.
Boundary: Repo-local JSON/report interpretation only; no subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITY_TASKS_JSON
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITIES_JSON
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITY_SYNC_POLICY_JSON
from di_effect_tooling.repo.opportunity_defaults import SKILLS_OPPORTUNITY_TASKS_JSON
from di_effect_tooling.repo.opportunity_sync_skip_summary import summarize_open_skip_breakdown
from di_effect_tooling.repo.skill_discovery_health import summarize_input_health
from di_effect_tooling.workflow.telemetry import parse_int
from di_effect_tooling.workflow.telemetry import parse_utc_timestamp

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_bundle_command',
    'describe_opportunity_sync_snapshot',
    'load_refactor_sync_summary',
    'load_skill_discovery_health',
    'load_skill_sync_summary',
]

# ============================================================================
# Public API
# ============================================================================

_PROFILE_DEFAULT = 'unattended'
_LATEST_KNOWN_SYNC_SNAPSHOT_STALE_HOURS = 24
_CAPACITY_SKIP_REASONS = {'max_actions_reached'}
_CONVERGED_SKIP_REASONS = {'already_open'}
_BUSINESS_SKIP_REASONS = {'not_reopen_eligible', 'not_promotion_ready'}
_BUSINESS_SKIP_REASON_PREFIXES = ('below_',)
_UNATTENDED_SKILL_SYNC_CANARY_CREATE_LIMIT = 1


def build_bundle_command(*, profile: str = _PROFILE_DEFAULT, fail_fast: bool = False) -> List[str]:
    """Build the CLI command used by schedules and inline curator execution.

    Args:
        profile (str): Bundle profile name.
        fail_fast (bool): Whether to stop after the first failed step.

    Returns:
        List[str]: Executable command tokens.
    """
    command = [
        sys.executable,
        '-m',
        'scripts.maintenance.run_opportunity_learning_tune',
        '--profile',
        str(profile).strip().lower() or _PROFILE_DEFAULT,
    ]
    command.append('--fail-fast' if bool(fail_fast) else '--keep-going')
    return command


def load_skill_discovery_health(*, root: Path) -> Dict[str, object]:
    """Load compact health snapshot from the latest skill opportunities report.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, object]: Discovery health summary.
    """
    report_path = root / SKILLS_OPPORTUNITIES_JSON
    if not report_path.exists():
        return {
            'report_path': str(report_path),
            'report_present': False,
            'generated_at': '',
            'status': 'missing',
            'message': 'Skill opportunities report missing.',
            'inputs_status': 'missing',
            'degraded_inputs': [],
            'blocking_inputs': [],
            'warning_inputs': [],
            'advisory_inputs': [],
            'opportunity_count': 0,
            'selected_domain_count': 0,
        }
    payload = _load_json(report_path)
    diagnostics = payload.get('diagnostics')
    if not isinstance(diagnostics, dict):
        diagnostics = {}
    opportunities = payload.get('opportunities')
    if not isinstance(opportunities, list):
        opportunities = []
    input_summary = summarize_input_health(diagnostics.get('input_health') or diagnostics)
    degraded_inputs = input_summary.get('degraded_inputs')
    blocking_inputs = input_summary.get('blocking_inputs')
    warning_inputs = input_summary.get('warning_inputs')
    advisory_inputs = input_summary.get('advisory_inputs')
    selected_domain_count = parse_int(diagnostics.get('selected_domain_count'))
    return {
        'report_path': str(report_path),
        'report_present': True,
        'generated_at': str(payload.get('generated_at') or ''),
        'status': str(diagnostics.get('status') or 'unknown'),
        'message': str(diagnostics.get('message') or ''),
        'inputs_status': str(input_summary.get('inputs_status') or 'healthy'),
        'degraded_inputs': list(degraded_inputs) if isinstance(degraded_inputs, list) else [],
        'blocking_inputs': list(blocking_inputs) if isinstance(blocking_inputs, list) else [],
        'warning_inputs': list(warning_inputs) if isinstance(warning_inputs, list) else [],
        'advisory_inputs': list(advisory_inputs) if isinstance(advisory_inputs, list) else [],
        'opportunity_count': len(opportunities),
        'selected_domain_count': selected_domain_count
        if selected_domain_count is not None
        else len(opportunities),
    }


def load_skill_sync_summary(*, root: Path) -> Dict[str, object]:
    """Load compact summary from the latest skill task sync report.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, object]: Skill sync summary.
    """
    return _load_opportunity_sync_summary(
        root=root,
        report_relative_path=SKILLS_OPPORTUNITY_TASKS_JSON,
    )


def load_refactor_sync_summary(*, root: Path) -> Dict[str, object]:
    """Load compact summary from the latest refactor task sync report.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, object]: Refactor sync summary.
    """
    return _load_opportunity_sync_summary(
        root=root,
        report_relative_path=REFACTOR_OPPORTUNITY_TASKS_JSON,
    )


def describe_opportunity_sync_snapshot(summary: object) -> Dict[str, object]:
    """Describe one latest-known opportunity sync snapshot for operator surfaces.

    Args:
        summary (object): Raw sync summary.

    Returns:
        Dict[str, object]: Snapshot view with freshness metadata.
    """
    payload = summary if isinstance(summary, dict) else {}
    operator_view = _build_sync_operator_view(payload)
    if not bool(payload.get('report_present')):
        return {
            'report_status': 'missing',
            'generated_at': 'none',
            'age_minutes': 'none',
            **operator_view,
        }
    report_path_text = str(payload.get('report_path') or '').strip()
    if not report_path_text:
        return {
            'report_status': 'missing',
            'generated_at': 'none',
            'age_minutes': 'none',
            **operator_view,
        }
    freshness = _describe_latest_known_sync_snapshot(
        report_path=Path(report_path_text),
        generated_at=str(payload.get('generated_at') or ''),
    )
    age_minutes = freshness.get('age_minutes')
    return {
        'report_status': str(freshness.get('status') or 'unknown'),
        'generated_at': str(freshness.get('reported_at') or 'unknown'),
        'age_minutes': age_minutes if age_minutes not in (None, '') else 'none',
        **operator_view,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _build_skill_sync_command(*, python: str, profile: str) -> List[str]:
    """Build the sync command, using canary mode for unattended runs.

    Args:
        python (str): Python executable path.
        profile (str): Bundle profile name.

    Returns:
        List[str]: Sync command tokens.
    """
    command = [
        python,
        '-m',
        'scripts.maintenance.sync_skill_evolution_tasks',
        '--apply',
        '--policy-json',
        SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
    ]
    if str(profile).strip().lower() == _PROFILE_DEFAULT:
        command.extend(
            [
                '--apply-mode',
                'canary',
                '--canary-create-limit',
                str(_UNATTENDED_SKILL_SYNC_CANARY_CREATE_LIMIT),
            ]
        )
    return command


def _load_opportunity_sync_summary(
    *,
    root: Path,
    report_relative_path: str,
) -> Dict[str, object]:
    """Load compact summary from one opportunity task sync report.

    Args:
        root (Path): Repository root.
        report_relative_path (str): Report path relative to the repo root.

    Returns:
        Dict[str, object]: Compact sync summary.
    """
    report_path = root / str(report_relative_path)
    if not report_path.exists():
        return _empty_opportunity_sync_summary(report_path=report_path)
    payload = _load_json(report_path)
    inputs = payload.get('inputs')
    if not isinstance(inputs, dict):
        inputs = {}
    metrics = payload.get('metrics')
    if not isinstance(metrics, dict):
        metrics = {}
    planning = payload.get('planning')
    if not isinstance(planning, dict):
        planning = {}
    actions = payload.get('actions')
    if not isinstance(actions, list):
        actions = []
    skip_summary = _summarize_skip_reasons(planning.get('skip_reasons'))
    open_skip_summary = summarize_open_skip_breakdown(
        skip_reasons=skip_summary.get('skip_reasons'),
        skipped=planning.get('skipped'),
        stale_hours=inputs.get('open_task_stale_hours'),
    )
    preview_actions = _count_action_statuses(actions, status='planned')
    if preview_actions == 0 and not bool(payload.get('apply')):
        preview_actions = int(metrics.get('planned_actions') or 0)
    return {
        **_empty_opportunity_sync_summary(report_path=report_path),
        'report_present': True,
        'generated_at': str(payload.get('generated_at') or ''),
        'work_provider': str(inputs.get('work_provider') or ''),
        'apply': bool(payload.get('apply')),
        'apply_mode': str(inputs.get('apply_mode') or ''),
        'planned_actions': int(metrics.get('planned_actions') or 0),
        'refresh_planned': int(planning.get('refresh_planned') or 0),
        'preview_actions': preview_actions,
        'skipped_opportunities': int(
            metrics.get('skipped_opportunities') or planning.get('skipped_total') or 0
        ),
        'failed_actions': int(metrics.get('failed_actions') or 0),
        **skip_summary,
        **open_skip_summary,
    }


def _empty_opportunity_sync_summary(*, report_path: Path) -> Dict[str, object]:
    """Return one empty opportunity sync summary with stable keys.

    Args:
        report_path (Path): Target report path.

    Returns:
        Dict[str, object]: Empty summary payload.
    """
    return {
        'report_path': str(report_path),
        'report_present': False,
        'generated_at': '',
        'work_provider': '',
        'apply': False,
        'apply_mode': '',
        'planned_actions': 0,
        'refresh_planned': 0,
        'preview_actions': 0,
        'skipped_opportunities': 0,
        'failed_actions': 0,
        'skip_reasons': {},
        'top_skip_reason': '',
        'top_skip_count': 0,
        'top_skip_summary': 'none',
        'capacity_skip_count': 0,
        'capacity_top_skip_reason': '',
        'capacity_top_skip_count': 0,
        'capacity_top_skip_summary': 'none',
        'converged_skip_count': 0,
        'converged_top_skip_reason': '',
        'converged_top_skip_count': 0,
        'converged_top_skip_summary': 'none',
        'business_skip_count': 0,
        'business_top_skip_reason': '',
        'business_top_skip_count': 0,
        'business_top_skip_summary': 'none',
        'open_skip_count': 0,
        'fresh_open_skip_count': 0,
        'stale_open_skip_count': 0,
        'unknown_open_skip_count': 0,
        'open_skip_summary': '0(none)',
        'other_skip_count': 0,
        'other_top_skip_reason': '',
        'other_top_skip_count': 0,
        'other_top_skip_summary': 'none',
    }


def _load_json(path: Path) -> Dict[str, object]:
    """Load one JSON object with safe fallback.

    Args:
        path (Path): JSON file path.

    Returns:
        Dict[str, object]: Loaded JSON object, or an empty dict.
    """
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    if isinstance(payload, dict):
        return payload
    return {}


def _count_action_statuses(rows: object, *, status: str) -> int:
    """Count action rows with one specific status token.

    Args:
        rows (object): Candidate action rows.
        status (str): Status token to count.

    Returns:
        int: Matching action count.
    """
    if not isinstance(rows, list):
        return 0
    token = str(status or '').strip().lower()
    if not token:
        return 0
    count = 0
    for row in rows:
        if not isinstance(row, dict):
            continue
        if str(row.get('status') or '').strip().lower() == token:
            count += 1
    return count


def _build_sync_operator_view(summary: object) -> Dict[str, object]:
    """Build one operator-facing sync summary view with stable string fields.

    Args:
        summary (object): Raw sync summary.

    Returns:
        Dict[str, object]: Operator-friendly sync fields.
    """
    payload = summary if isinstance(summary, dict) else {}
    return {
        'provider': str(payload.get('work_provider') or 'unknown'),
        'execution_mode': 'apply' if bool(payload.get('apply')) else 'dry-run',
        'apply_mode': str(payload.get('apply_mode') or 'unknown'),
        'planned': str(payload.get('planned_actions') or 0),
        'refreshed': str(payload.get('refresh_planned') or 0),
        'preview_actions': str(payload.get('preview_actions') or 0),
        'skipped': int(payload.get('skipped_opportunities') or 0),
        'top_skip': str(payload.get('top_skip_summary') or 'none'),
        'open_skips': str(payload.get('open_skip_summary') or '0(none)'),
        'capacity_skips': _format_skip_bucket_summary(
            count=int(payload.get('capacity_skip_count') or 0),
            top_summary=str(payload.get('capacity_top_skip_summary') or 'none'),
        ),
        'converged_skips': _format_skip_bucket_summary(
            count=int(payload.get('converged_skip_count') or 0),
            top_summary=str(payload.get('converged_top_skip_summary') or 'none'),
        ),
        'business_skips': _format_skip_bucket_summary(
            count=int(payload.get('business_skip_count') or 0),
            top_summary=str(payload.get('business_top_skip_summary') or 'none'),
        ),
    }


def _describe_latest_known_sync_snapshot(
    *,
    report_path: Path,
    generated_at: str,
) -> Dict[str, object]:
    """Describe latest-known sync snapshot freshness.

    Args:
        report_path (Path): Sync report path.
        generated_at (str): Payload timestamp.

    Returns:
        Dict[str, object]: Freshness metadata.
    """
    if not report_path.exists():
        return {
            'status': 'missing',
            'reported_at': 'none',
            'age_minutes': 'none',
        }
    parsed_generated_at = parse_utc_timestamp(str(generated_at or ''))
    modified_at = datetime.fromtimestamp(report_path.stat().st_mtime, tz=timezone.utc)
    reported_at = parsed_generated_at or modified_at
    current_time = datetime.now(timezone.utc)
    age_minutes = max(0, int((current_time - reported_at).total_seconds() // 60))
    stale_cutoff = current_time - timedelta(hours=_LATEST_KNOWN_SYNC_SNAPSHOT_STALE_HOURS)
    return {
        'status': 'fresh' if reported_at >= stale_cutoff else 'stale',
        'reported_at': reported_at.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'age_minutes': age_minutes,
    }


def _top_skip_reason(raw: object) -> Tuple[str, int]:
    """Return the top skip reason/count pair from one sync planning payload.

    Args:
        raw (object): Raw skip-reason mapping.

    Returns:
        Tuple[str, int]: Top reason and count.
    """
    if not isinstance(raw, dict):
        return '', 0
    best_reason = ''
    best_count = 0
    for key, value in raw.items():
        reason = str(key or '').strip()
        if not reason:
            continue
        try:
            count = int(value or 0)
        except (TypeError, ValueError):
            continue
        if count > best_count or (count == best_count and reason < best_reason):
            best_reason = reason
            best_count = count
    return best_reason, best_count


def _summarize_skip_reasons(raw: object) -> Dict[str, object]:
    """Summarize sync skip reasons into overall and bucketed views.

    Args:
        raw (object): Raw skip-reason mapping.

    Returns:
        Dict[str, object]: Summarized skip buckets.
    """
    normalized = _normalize_skip_reasons(raw)
    top_skip_reason, top_skip_count = _top_skip_reason(normalized)
    capacity_reasons = {
        reason: count
        for reason, count in normalized.items()
        if _skip_reason_bucket(reason) == 'capacity'
    }
    converged_reasons = {
        reason: count
        for reason, count in normalized.items()
        if _skip_reason_bucket(reason) == 'converged'
    }
    business_reasons = {
        reason: count
        for reason, count in normalized.items()
        if _skip_reason_bucket(reason) == 'business'
    }
    other_reasons = {
        reason: count
        for reason, count in normalized.items()
        if _skip_reason_bucket(reason) == 'other'
    }
    capacity_top_reason, capacity_top_count = _top_skip_reason(capacity_reasons)
    converged_top_reason, converged_top_count = _top_skip_reason(converged_reasons)
    business_top_reason, business_top_count = _top_skip_reason(business_reasons)
    other_top_reason, other_top_count = _top_skip_reason(other_reasons)
    return {
        'skip_reasons': normalized,
        'top_skip_reason': top_skip_reason,
        'top_skip_count': top_skip_count,
        'top_skip_summary': _format_top_skip_summary(top_skip_reason, top_skip_count),
        'capacity_skip_count': sum(capacity_reasons.values()),
        'capacity_top_skip_reason': capacity_top_reason,
        'capacity_top_skip_count': capacity_top_count,
        'capacity_top_skip_summary': _format_top_skip_summary(
            capacity_top_reason,
            capacity_top_count,
        ),
        'converged_skip_count': sum(converged_reasons.values()),
        'converged_top_skip_reason': converged_top_reason,
        'converged_top_skip_count': converged_top_count,
        'converged_top_skip_summary': _format_top_skip_summary(
            converged_top_reason,
            converged_top_count,
        ),
        'business_skip_count': sum(business_reasons.values()),
        'business_top_skip_reason': business_top_reason,
        'business_top_skip_count': business_top_count,
        'business_top_skip_summary': _format_top_skip_summary(
            business_top_reason,
            business_top_count,
        ),
        'other_skip_count': sum(other_reasons.values()),
        'other_top_skip_reason': other_top_reason,
        'other_top_skip_count': other_top_count,
        'other_top_skip_summary': _format_top_skip_summary(other_top_reason, other_top_count),
    }


def _normalize_skip_reasons(raw: object) -> Dict[str, int]:
    """Normalize raw skip reasons into a stable reason-to-count map.

    Args:
        raw (object): Raw skip-reason mapping.

    Returns:
        Dict[str, int]: Normalized reason counts.
    """
    if not isinstance(raw, dict):
        return {}
    normalized: Dict[str, int] = {}
    for key, value in raw.items():
        reason = str(key or '').strip()
        if not reason:
            continue
        try:
            count = int(value or 0)
        except (TypeError, ValueError):
            continue
        if count <= 0:
            continue
        normalized[reason] = count
    return normalized


def _skip_reason_bucket(reason: str) -> str:
    """Classify one skip reason into capacity, business, converged, or other.

    Args:
        reason (str): Skip reason token.

    Returns:
        str: Bucket name.
    """
    token = str(reason or '').strip()
    if not token:
        return 'other'
    if token in _CAPACITY_SKIP_REASONS or token.endswith('_limited'):
        return 'capacity'
    if token in _CONVERGED_SKIP_REASONS:
        return 'converged'
    if token in _BUSINESS_SKIP_REASONS or token.startswith(_BUSINESS_SKIP_REASON_PREFIXES):
        return 'business'
    return 'other'


def _format_top_skip_summary(reason: str, count: int) -> str:
    """Format one compact top skip summary token.

    Args:
        reason (str): Skip reason token.
        count (int): Reason count.

    Returns:
        str: Compact summary token.
    """
    token = str(reason or '').strip()
    if not token or int(count) <= 0:
        return 'none'
    return '{0}:{1}'.format(token, int(count))


def _format_skip_bucket_summary(*, count: int, top_summary: str) -> str:
    """Format one bucket summary as total(top-reason:count).

    Args:
        count (int): Total bucket count.
        top_summary (str): Top-reason summary token.

    Returns:
        str: Formatted bucket summary.
    """
    total = int(count or 0)
    top = str(top_summary or '').strip() or 'none'
    return '{0}({1})'.format(total, top)
