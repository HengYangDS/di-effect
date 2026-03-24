"""Generate Temporal capacity/performance report from runtime artifacts."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_TEMPORAL_CAPACITY_REPORT_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.policy_loader import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_PROFILE_ENV = 'DI_EFFECT_GENERATE_TEMPORAL_CAPACITY_REPORT_PROFILE_PATH'
_PROFILE_DEFAULT_REL = Path('.config/tooling/automation/generate_temporal_capacity_report.toml')
_PROFILE_PKGDATA_REL = (
    'pkgdata',
    'profiles',
    'automation',
    'generate_temporal_capacity_report.toml',
)
_PROFILE = load_toml_pkgdata_profile_strict(
    package='di_effect_tooling',
    pkgdata_rel=_PROFILE_PKGDATA_REL,
    default_rel=_PROFILE_DEFAULT_REL,
    env_key=_PROFILE_ENV,
)
_DEFAULTS = SimpleNamespace(
    temporal_report_path=str(_PROFILE['defaults']['temporal_report_path']),
    autonomy_report_path=str(_PROFILE['defaults']['autonomy_report_path']),
    dispatch_path=str(_PROFILE['defaults']['dispatch_path']),
    process_inventory_path=str(_PROFILE['defaults']['process_inventory_path']),
    report_path=str(_PROFILE['defaults']['report_path'] or AUTONOMY_TEMPORAL_CAPACITY_REPORT_JSON),
    max_dispatch_rows=int(_PROFILE['defaults']['max_dispatch_rows']),
    max_running_workflows=int(_PROFILE['defaults']['max_running_workflows']),
    max_submission_failure_rate=float(_PROFILE['defaults']['max_submission_failure_rate']),
    require_process_inventory=bool(_PROFILE['defaults']['require_process_inventory']),
    strict=bool(_PROFILE['defaults']['strict']),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate capacity report for Temporal-first runtime.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    temporal_report_path: str = typer.Option(
        _DEFAULTS.temporal_report_path, '--temporal-report-path'
    ),
    autonomy_report_path: str = typer.Option(
        _DEFAULTS.autonomy_report_path, '--autonomy-report-path'
    ),
    dispatch_path: str = typer.Option(_DEFAULTS.dispatch_path, '--dispatch-path'),
    process_inventory_path: str = typer.Option(
        _DEFAULTS.process_inventory_path,
        '--process-inventory-path',
    ),
    report_path: str = typer.Option(_DEFAULTS.report_path, '--report-path'),
    max_dispatch_rows: int = typer.Option(
        _DEFAULTS.max_dispatch_rows, '--max-dispatch-rows', min=1
    ),
    max_running_workflows: int = typer.Option(
        _DEFAULTS.max_running_workflows,
        '--max-running-workflows',
        min=0,
    ),
    max_submission_failure_rate: float = typer.Option(
        _DEFAULTS.max_submission_failure_rate,
        '--max-submission-failure-rate',
        min=0.0,
        max=1.0,
    ),
    require_process_inventory: bool = typer.Option(
        _DEFAULTS.require_process_inventory,
        '--require-process-inventory/--allow-missing-process-inventory',
    ),
    strict: bool = typer.Option(_DEFAULTS.strict, '--strict/--no-strict'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate capacity report from existing runtime artifacts."""
    args = SimpleNamespace(
        temporal_report_path=temporal_report_path,
        autonomy_report_path=autonomy_report_path,
        dispatch_path=dispatch_path,
        process_inventory_path=process_inventory_path,
        report_path=report_path,
        max_dispatch_rows=max_dispatch_rows,
        max_running_workflows=max_running_workflows,
        max_submission_failure_rate=max_submission_failure_rate,
        require_process_inventory=require_process_inventory,
        strict=strict,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Generate report and enforce optional thresholds."""
    root = repo_root()
    temporal_report_path = resolve_repo_path(root, str(args.temporal_report_path))
    autonomy_report_path = resolve_repo_path(root, str(args.autonomy_report_path))
    dispatch_path = resolve_repo_path(root, str(args.dispatch_path))
    process_inventory_path = resolve_repo_path(root, str(args.process_inventory_path))
    report_path = resolve_repo_path(root, str(args.report_path))
    max_rows = int(args.max_dispatch_rows)
    max_running_workflows = int(args.max_running_workflows)
    max_submission_failure_rate = float(args.max_submission_failure_rate)

    temporal_report = _read_json(temporal_report_path)
    autonomy_report = _read_json(autonomy_report_path)
    process_inventory = _read_json(process_inventory_path)
    dispatch_rows = _read_dispatch_rows(dispatch_path, max_rows=max_rows)

    dispatch_summary = _summarize_dispatch(dispatch_rows)
    service_summary = _summarize_service_health(temporal_report, autonomy_report)
    process_summary = _summarize_process_inventory(process_inventory)
    derived = _build_derived_metrics(
        dispatch_summary=dispatch_summary,
        temporal_report=temporal_report,
    )
    issues = _collect_issues(
        service_summary=service_summary,
        derived=derived,
        max_running_workflows=max_running_workflows,
        max_submission_failure_rate=max_submission_failure_rate,
    )
    if not temporal_report_path.exists():
        issues.append('missing_temporal_runtime_report')
    if not autonomy_report_path.exists():
        issues.append('missing_autonomy_runtime_report')
    if not dispatch_path.exists():
        issues.append('missing_temporal_dispatch_report')
    if bool(args.require_process_inventory) and not process_inventory_path.exists():
        issues.append('missing_runtime_process_inventory')
    issues = _dedupe_items(issues)

    payload = {
        'generated_at': _utc_now(),
        'inputs': {
            'temporal_report_path': str(temporal_report_path),
            'autonomy_report_path': str(autonomy_report_path),
            'dispatch_path': str(dispatch_path),
            'process_inventory_path': str(process_inventory_path),
            'max_dispatch_rows': max_rows,
        },
        'thresholds': {
            'max_running_workflows': max_running_workflows,
            'max_submission_failure_rate': max_submission_failure_rate,
            'require_process_inventory': bool(args.require_process_inventory),
            'strict': bool(args.strict),
        },
        'service_summary': service_summary,
        'process_summary': process_summary,
        'dispatch_summary': dispatch_summary,
        'derived_metrics': derived,
        'issues': issues,
        'ok': not issues,
    }
    _write_json(report_path, payload)
    emit_line(
        'Temporal capacity report generated: issues={0} report={1}'.format(
            len(issues),
            report_path,
        )
    )
    if bool(args.strict) and issues:
        return 1
    return 0


def _summarize_service_health(
    temporal_report: object,
    autonomy_report: object,
) -> Dict[str, object]:
    """Extract service health summary from runtime reports."""
    temporal_status = {}
    if isinstance(temporal_report, dict):
        status = temporal_report.get('status')
        if isinstance(status, dict):
            temporal_status = status
    autonomy_status = {}
    if isinstance(autonomy_report, dict):
        status = autonomy_report.get('docker_status')
        if isinstance(status, dict):
            autonomy_status = status
    return {
        'temporal_all_required_running': bool(temporal_status.get('all_required_running')),
        'temporal_all_required_healthy': bool(temporal_status.get('all_required_healthy')),
        'temporal_non_running_required_services': list(
            temporal_status.get('non_running_required_services') or []
        ),
        'temporal_unhealthy_required_services': list(
            temporal_status.get('unhealthy_required_services') or []
        ),
        'autonomy_all_required_running': bool(autonomy_status.get('all_required_running')),
        'autonomy_all_required_healthy': bool(autonomy_status.get('all_required_healthy')),
        'autonomy_non_running_required_services': list(
            autonomy_status.get('non_running_required_services') or []
        ),
        'autonomy_unhealthy_required_services': list(
            autonomy_status.get('unhealthy_required_services') or []
        ),
    }


def _summarize_process_inventory(payload: object) -> Dict[str, object]:
    """Extract service/process cardinality from process inventory."""
    service_inventory = {}
    if isinstance(payload, dict):
        candidate = payload.get('service_inventory')
        if isinstance(candidate, dict):
            service_inventory = candidate
    process_counts: Dict[str, int] = {}
    running_services: List[str] = []
    for service_name, row in service_inventory.items():
        if not isinstance(row, dict):
            continue
        processes = row.get('processes')
        count = len(processes) if isinstance(processes, list) else 0
        process_counts[str(service_name)] = int(count)
        if bool(row.get('running')):
            running_services.append(str(service_name))
    return {
        'services_observed': sorted(process_counts.keys()),
        'running_services': sorted(running_services),
        'process_counts': process_counts,
        'total_processes': int(sum(process_counts.values())),
    }


def _summarize_dispatch(rows: Sequence[Dict[str, object]]) -> Dict[str, object]:
    """Summarize dispatch JSONL rows."""
    submitted_count = 0
    submission_failure_count = 0
    submission_failure_reasons: Dict[str, int] = {}
    workflows: List[str] = []
    workflow_status_counts: Dict[str, int] = {}
    for row in rows:
        dispatch = row.get('dispatch')
        if not isinstance(dispatch, dict):
            continue
        if bool(dispatch.get('submitted')):
            submitted_count += 1
            workflow_id = str(dispatch.get('workflow_id') or '').strip()
            status = str(dispatch.get('workflow_status') or '').strip()
            if workflow_id:
                if workflow_id not in workflows:
                    workflows.append(workflow_id)
                if status:
                    workflow_status_counts[status] = int(workflow_status_counts.get(status, 0)) + 1
            continue
        submission_failure_count += 1
        reason = str(dispatch.get('reason') or 'unknown').strip() or 'unknown'
        submission_failure_reasons[reason] = int(submission_failure_reasons.get(reason, 0)) + 1
    return {
        'rows_analyzed': len(rows),
        'submitted_count': submitted_count,
        'submission_failure_count': submission_failure_count,
        'submission_failure_reasons': submission_failure_reasons,
        'workflow_ids': workflows,
        'workflow_status_counts': workflow_status_counts,
    }


def _build_derived_metrics(
    *,
    dispatch_summary: Dict[str, object],
    temporal_report: object,
) -> Dict[str, object]:
    """Build normalized metrics used by thresholds."""
    submitted_count = int(dispatch_summary.get('submitted_count', 0) or 0)
    submission_failure_count = int(dispatch_summary.get('submission_failure_count', 0) or 0)
    submission_attempt_count = submitted_count + submission_failure_count
    submission_failure_rate = (
        float(submission_failure_count) / float(submission_attempt_count)
        if submission_attempt_count > 0
        else 0.0
    )
    running_workflows = 0
    if isinstance(temporal_report, dict):
        dispatch = temporal_report.get('dispatch_summary')
        if isinstance(dispatch, dict):
            status_counts = dispatch.get('workflow_status_counts')
            if isinstance(status_counts, dict):
                running_workflows = int(status_counts.get('Running', 0) or 0)
        if running_workflows == 0:
            status_counts = dispatch_summary.get('workflow_status_counts')
            if isinstance(status_counts, dict):
                running_workflows = int(status_counts.get('Running', 0) or 0)
    return {
        'submission_attempt_count': submission_attempt_count,
        'submission_failure_rate': submission_failure_rate,
        'running_workflow_count': running_workflows,
    }


def _collect_issues(
    *,
    service_summary: Dict[str, object],
    derived: Dict[str, object],
    max_running_workflows: int,
    max_submission_failure_rate: float,
) -> List[str]:
    """Collect threshold and health violations."""
    issues: List[str] = []
    if not bool(service_summary.get('temporal_all_required_running')):
        issues.append('temporal_required_services_not_running')
    if not bool(service_summary.get('temporal_all_required_healthy')):
        issues.append('temporal_required_services_unhealthy')
    if not bool(service_summary.get('autonomy_all_required_running')):
        issues.append('autonomy_required_services_not_running')
    if not bool(service_summary.get('autonomy_all_required_healthy')):
        issues.append('autonomy_required_services_unhealthy')
    if int(derived.get('running_workflow_count', 0)) > int(max_running_workflows):
        issues.append('temporal_running_workflows_exceeded')
    if float(derived.get('submission_failure_rate', 0.0)) > float(max_submission_failure_rate):
        issues.append('temporal_submission_failure_rate_exceeded')
    return issues


def _read_dispatch_rows(path: Path, *, max_rows: int) -> List[Dict[str, object]]:
    """Read dispatch JSONL rows."""
    if not path.exists():
        return []
    rows: List[Dict[str, object]] = []
    try:
        for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
            text = str(line).strip()
            if not text:
                continue
            payload = _parse_json(text)
            if isinstance(payload, dict):
                rows.append(payload)
    except OSError:
        return []
    if len(rows) <= max_rows:
        return rows
    return rows[-max_rows:]


def _read_json(path: Path) -> object:
    """Read JSON object from path."""
    if not path.exists():
        return {}
    try:
        return _parse_json(path.read_text(encoding='utf-8', errors='replace'))
    except OSError:
        return {}


def _parse_json(raw: str) -> object:
    """Parse JSON defensively."""
    text = str(raw or '').strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except ValueError:
        return {}


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write report JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _dedupe_items(items: Sequence[str]) -> List[str]:
    """Return stable deduplicated strings."""
    out: List[str] = []
    for item in items:
        value = str(item).strip()
        if value and value not in out:
            out.append(value)
    return out


def _utc_now() -> str:
    """Return UTC timestamp string."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
