"""Explicit authority-projection commands for the local-first agents CLI.

Responsibility: Project local control-plane task state into the configured external authority.
Usage: Call run_project() from CLI wiring after local runtime work is ready for explicit projection.
Boundary: Reads local state, applies work-tracking env overlay, and mutates provider adapters only when requested.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List

from di_effect_cli.agents.io.output import emit_json
from di_effect_cli.agents.io.output import fail
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.work_tracking_defaults import work_tracking_state_mirror_runtime_json
from di_effect_tooling.work_tracking.mirror import DEFAULT_STATE_MIRROR_OWNER
from di_effect_tooling.work_tracking.mirror import STATE_MIRROR_FIELDS
from di_effect_tooling.work_tracking.mirror import apply_state_mirror_plan
from di_effect_tooling.work_tracking.mirror import build_state_mirror_plan
from di_effect_tooling.work_tracking.mirror import collect_state_mirror_errors
from di_effect_tooling.work_tracking.mirror import count_state_mirror_actions
from di_effect_tooling.work_tracking.provider import resolve_control_plane_lock_status
from di_effect_tooling.work_tracking.runtime_env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from di_effect_tooling.work_tracking.runtime_env import load_work_tracking_env_overlay
from di_effect_tooling.work_tracking.runtime_env import temporary_env_overlay
from di_effect_tooling.work_tracking.tasks import load_work_item_state

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'WORK_TRACKING_MCP_FALLBACK_OPTION_HELP',
    'run_project',
]

# ============================================================================
# Types and Constants
# ============================================================================

_LOCAL_RUNTIME_PROVIDER = 'control_plane'
DEFAULT_ENV_FILE = TOOLS_ENV_LOCAL_REL
_DEFAULT_REPORT_SUFFIX = 'agents_project'

# ============================================================================
# Public API
# ============================================================================


def run_project(args: SimpleNamespace) -> int:
    """Project local control-plane task state into the configured authority provider.

    Args:
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        int: Exit code (0 on success).
    """
    json_lines = bool(getattr(args, 'json_lines', False))
    json_output = bool(getattr(args, 'json', False) or json_lines)
    authority_status = resolve_control_plane_lock_status(
        None,
        allow_adapter_mode=False,
        enforce_single_master=True,
    )
    authority_provider = _authority_provider(authority_status)
    if not authority_provider:
        return fail('Unable to resolve the configured authority provider.')
    if authority_provider == _LOCAL_RUNTIME_PROVIDER:
        return fail(
            'Configured authority plane is control_plane; explicit provider projection is not required.'
        )

    root = repo_root()
    overlay, overlay_meta = load_work_tracking_env_overlay(
        root=root,
        env_file=str(getattr(args, 'env_file', DEFAULT_ENV_FILE) or DEFAULT_ENV_FILE),
        no_env_file=bool(getattr(args, 'no_env_file', False)),
        use_mcp_auth_token_fallback=bool(getattr(args, 'use_mcp_auth_token_fallback', True)),
    )
    source_state: Dict[str, Dict] = {}
    target_state: Dict[str, Dict] = {}
    source_meta: Dict[str, object] = {}
    target_meta: Dict[str, object] = {}
    state_errors: List[str] = []
    plan: List[Dict[str, object]] = []
    actions: List[Dict[str, object]] = []
    with temporary_env_overlay(overlay):
        source_state, source_meta = load_work_item_state(_LOCAL_RUNTIME_PROVIDER)
        target_state, target_meta = load_work_item_state(authority_provider)
        state_errors = collect_state_mirror_errors(
            source_meta=source_meta,
            target_meta=target_meta,
        )
        if state_errors:
            actions = [
                {
                    'action': 'load-state',
                    'task_id': '',
                    'status': 'failed',
                    'message': message,
                }
                for message in state_errors
            ]
        else:
            plan = build_state_mirror_plan(
                source_provider=_LOCAL_RUNTIME_PROVIDER,
                target_provider=authority_provider,
                source_state=source_state,
                target_state=target_state,
                prune_stale=bool(getattr(args, 'prune_stale', False)),
            )
            actions = apply_state_mirror_plan(
                plan=plan,
                apply=bool(getattr(args, 'apply', False)),
                target_provider=authority_provider,
                owner=str(
                    getattr(args, 'owner', DEFAULT_STATE_MIRROR_OWNER) or DEFAULT_STATE_MIRROR_OWNER
                ),
            )
    failed = [item for item in actions if str(item.get('status') or '') == 'failed']
    report_rel = _report_json_path(authority_provider=authority_provider, args=args)
    report_path = root / report_rel
    report = {
        'generated_at': _utc_now(),
        'command_surface': 'agents.project',
        'source_provider': _LOCAL_RUNTIME_PROVIDER,
        'target_provider': authority_provider,
        'apply': bool(getattr(args, 'apply', False)),
        'prune_stale': bool(getattr(args, 'prune_stale', False)),
        'mirror_fields': list(STATE_MIRROR_FIELDS),
        'authority_status': dict(authority_status),
        'inputs': {
            'env_file': str(getattr(args, 'env_file', DEFAULT_ENV_FILE) or DEFAULT_ENV_FILE),
            'no_env_file': bool(getattr(args, 'no_env_file', False)),
            'use_mcp_auth_token_fallback': bool(getattr(args, 'use_mcp_auth_token_fallback', True)),
            'owner': str(
                getattr(args, 'owner', DEFAULT_STATE_MIRROR_OWNER) or DEFAULT_STATE_MIRROR_OWNER
            ),
            'report_json': report_rel.as_posix(),
        },
        'env_overlay': {
            'applied_keys': sorted(overlay.keys()),
            'applied_count': len(overlay),
            **overlay_meta,
        },
        'source': {
            'count': len(source_state),
            'metadata': source_meta,
        },
        'target': {
            'count': len(target_state),
            'metadata': target_meta,
        },
        'metrics': {
            'planned_actions': len(plan),
            'executed_actions': len(actions),
            'failed_actions': len(failed),
            'state_error_count': len(state_errors),
            'action_counts': count_state_mirror_actions(plan),
        },
        'state_errors': state_errors,
        'plan': plan,
        'actions': actions,
        'report_path': report_path.as_posix(),
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document(
        report_path,
        report,
        indent=2,
        ensure_ascii=True,
        encoding='utf-8',
    )

    if json_output:
        emit_json(report, json_lines=json_lines)
        return 1 if failed else 0

    _emit_projection_report(report=report, failed=failed)
    return 1 if failed else 0


# ============================================================================
# Private Helpers
# ============================================================================


def _authority_provider(authority_status: Dict[str, object]) -> str:
    """Return the normalized authority provider token.

    Args:
        authority_status (Dict[str, object]): Lock-status payload.

    Returns:
        str: Normalized authority provider token.
    """
    return (
        str(
            authority_status.get('single_master_provider') or authority_status.get('provider') or ''
        )
        .strip()
        .lower()
    )


def _report_json_path(*, authority_provider: str, args: SimpleNamespace) -> Path:
    """Resolve the report path used for one projection run.

    Args:
        authority_provider (str): Target authority provider.
        args (SimpleNamespace): Parsed CLI arguments.

    Returns:
        Path: Repo-relative report path.
    """
    explicit = str(getattr(args, 'report_json', '') or '').strip()
    if explicit:
        return Path(explicit)
    suffix = '{0}_{1}'.format(
        _DEFAULT_REPORT_SUFFIX,
        'apply' if bool(getattr(args, 'apply', False)) else 'plan',
    )
    return Path(work_tracking_state_mirror_runtime_json(authority_provider, suffix))


def _emit_projection_report(*, report: Dict[str, object], failed: List[Dict[str, object]]) -> None:
    """Emit a human-facing authority-projection report.

    Args:
        report (Dict[str, object]): Structured report payload.
        failed (List[Dict[str, object]]): Failed action rows.
    """
    metrics = report.get('metrics')
    metric_dict = metrics if isinstance(metrics, dict) else {}
    authority_status = report.get('authority_status')
    authority_dict = authority_status if isinstance(authority_status, dict) else {}
    state_errors = report.get('state_errors')
    state_error_list = state_errors if isinstance(state_errors, list) else []
    action_counts = metric_dict.get('action_counts')
    action_count_dict = action_counts if isinstance(action_counts, dict) else {}
    action_preview = [
        '{0}: {1}'.format(name, action_count_dict[name]) for name in sorted(action_count_dict)
    ]
    failure_bullets = [
        '{0} {1}: {2}'.format(
            str(item.get('action') or '').strip() or 'action',
            str(item.get('task_id') or '').strip() or '(none)',
            str(item.get('message') or '').strip() or 'failed',
        )
        for item in failed
    ]
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Source', report.get('source_provider')),
                ('Target', report.get('target_provider')),
                ('Mode', 'apply' if report.get('apply') else 'plan'),
                ('Planned actions', metric_dict.get('planned_actions')),
                ('Failed actions', metric_dict.get('failed_actions')),
                ('Report', report.get('report_path')),
            ],
        ),
        section_payload(
            'Authority',
            rows=[
                ('Provider ready', authority_dict.get('ready')),
                ('Locked', authority_dict.get('control_plane_locked')),
                ('Missing env', ', '.join(_normalized_lines(authority_dict.get('missing_env')))),
            ],
        ),
    ]
    if state_error_list:
        sections.append(
            section_payload('State Errors', bullets=_normalized_lines(state_error_list))
        )
    if failure_bullets:
        sections.append(section_payload('Failures', bullets=failure_bullets))
    if action_preview:
        sections.append(section_payload('Action Counts', bullets=action_preview))
    if not report.get('apply'):
        sections.append(
            section_payload(
                'Next',
                body=[
                    'Re-run with --apply to project local control-plane state into the authority provider.'
                ],
            )
        )
    emit_report(
        render_report_payload('Authority Projection', sections),
        report_type='agents_authority_projection',
        report_title='Authority Projection',
        report_sections=sections,
    )


def _normalized_lines(raw: object) -> List[str]:
    """Normalize one list-like payload into non-empty strings.

    Args:
        raw (object): Candidate list payload.

    Returns:
        List[str]: Normalized string lines.
    """
    if not isinstance(raw, list):
        return []
    return [str(item).strip() for item in raw if str(item).strip()]


def _utc_now() -> str:
    """Return one UTC timestamp string.

    Returns:
        str: Timestamp in UTC.
    """
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
