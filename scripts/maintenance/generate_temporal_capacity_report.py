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
from typing import Tuple

from di_effect_orchestration import temporal_autonomy as temporal_domain
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo import chronicle_runtime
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
    runtime_fact_path=str(_PROFILE['defaults']['runtime_fact_path']),
    process_inventory_path=str(_PROFILE['defaults']['process_inventory_path']),
    report_path=str(_PROFILE['defaults']['report_path'] or AUTONOMY_TEMPORAL_CAPACITY_REPORT_JSON),
    max_runtime_fact_rows=int(_PROFILE['defaults']['max_runtime_fact_rows']),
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
    runtime_fact_path: str = typer.Option(_DEFAULTS.runtime_fact_path, '--runtime-fact-path'),
    process_inventory_path: str = typer.Option(
        _DEFAULTS.process_inventory_path,
        '--process-inventory-path',
    ),
    report_path: str = typer.Option(_DEFAULTS.report_path, '--report-path'),
    max_runtime_fact_rows: int = typer.Option(
        _DEFAULTS.max_runtime_fact_rows, '--max-runtime-fact-rows', min=1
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
    args = prepare_cli_args(
        ctx,
        temporal_report_path=temporal_report_path,
        autonomy_report_path=autonomy_report_path,
        runtime_fact_path=runtime_fact_path,
        process_inventory_path=process_inventory_path,
        report_path=report_path,
        max_runtime_fact_rows=max_runtime_fact_rows,
        max_running_workflows=max_running_workflows,
        max_submission_failure_rate=max_submission_failure_rate,
        require_process_inventory=require_process_inventory,
        strict=strict,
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
    runtime_fact_path = resolve_repo_path(root, str(args.runtime_fact_path))
    process_inventory_path = resolve_repo_path(root, str(args.process_inventory_path))
    report_path = resolve_repo_path(root, str(args.report_path))
    max_rows = int(args.max_runtime_fact_rows)
    max_running_workflows = int(args.max_running_workflows)
    max_submission_failure_rate = float(args.max_submission_failure_rate)

    temporal_report = _read_json(temporal_report_path)
    autonomy_report = _read_json(autonomy_report_path)
    process_inventory = _read_json(process_inventory_path)
    runtime_fact_rows, runtime_facts = _read_runtime_rows(runtime_fact_path, max_rows=max_rows)

    runtime_fact_summary = _summarize_runtime_facts(runtime_fact_rows)
    runtime_fact_summary['available'] = bool(runtime_facts.get('available'))
    runtime_fact_summary['runtime_fact_source'] = str(runtime_facts.get('source') or '').strip()
    runtime_fact_summary['runtime_fact_path'] = str(runtime_facts.get('path') or runtime_fact_path)
    runtime_fact_summary['chronicle_path'] = str(runtime_facts.get('chronicle_path') or '')
    runtime_fact_summary['fallback_used'] = bool(runtime_facts.get('fallback_used'))
    service_summary = _summarize_service_health(temporal_report, autonomy_report)
    process_summary = _summarize_process_inventory(process_inventory)
    derived = _build_derived_metrics(
        runtime_fact_summary=runtime_fact_summary,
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
    if not bool(runtime_facts.get('available')):
        issues.append('missing_temporal_runtime_facts')
    if bool(args.require_process_inventory) and not process_inventory_path.exists():
        issues.append('missing_runtime_process_inventory')
    issues = _dedupe_items(issues)

    payload = {
        'generated_at': _utc_now(),
        'inputs': {
            'temporal_report_path': str(temporal_report_path),
            'autonomy_report_path': str(autonomy_report_path),
            'requested_runtime_fact_path': str(runtime_fact_path),
            'runtime_fact_source': str(runtime_facts.get('source') or '').strip(),
            'runtime_fact_path': str(runtime_facts.get('path') or runtime_fact_path),
            'chronicle_path': str(runtime_facts.get('chronicle_path') or ''),
            'process_inventory_path': str(process_inventory_path),
            'max_runtime_fact_rows': max_rows,
        },
        'thresholds': {
            'max_running_workflows': max_running_workflows,
            'max_submission_failure_rate': max_submission_failure_rate,
            'require_process_inventory': bool(args.require_process_inventory),
            'strict': bool(args.strict),
        },
        'service_summary': service_summary,
        'process_summary': process_summary,
        'runtime_fact_summary': runtime_fact_summary,
        'derived_metrics': derived,
        'issues': issues,
        'ok': not issues,
    }
    write_json_mapping(report_path, payload, ensure_parent=True)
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


def _summarize_runtime_facts(rows: Sequence[Dict[str, object]]) -> Dict[str, object]:
    """Summarize runtime fact rows."""
    submitted_count = 0
    submission_failure_count = 0
    submission_failure_reasons: Dict[str, int] = {}
    workflows: List[str] = []
    workflow_status_counts: Dict[str, int] = {}
    for row in rows:
        runtime_fact_row = temporal_domain.normalize_runtime_fact_row(row)
        if bool(runtime_fact_row.get('submitted')):
            submitted_count += 1
            workflow_id = str(runtime_fact_row.get('workflow_id') or '').strip()
            status = str(runtime_fact_row.get('workflow_status') or '').strip()
            if workflow_id:
                if workflow_id not in workflows:
                    workflows.append(workflow_id)
                if status:
                    workflow_status_counts[status] = int(workflow_status_counts.get(status, 0)) + 1
            continue
        submission_failure_count += 1
        reason = str(runtime_fact_row.get('reason') or 'unknown').strip() or 'unknown'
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
    runtime_fact_summary: Dict[str, object],
    temporal_report: object,
) -> Dict[str, object]:
    """Build normalized metrics used by thresholds."""
    submitted_count = int(runtime_fact_summary.get('submitted_count', 0) or 0)
    submission_failure_count = int(runtime_fact_summary.get('submission_failure_count', 0) or 0)
    submission_attempt_count = submitted_count + submission_failure_count
    submission_failure_rate = (
        float(submission_failure_count) / float(submission_attempt_count)
        if submission_attempt_count > 0
        else 0.0
    )
    running_workflows = 0
    if isinstance(temporal_report, dict):
        runtime_fact_snapshot = temporal_report.get('runtime_fact_summary')
        if isinstance(runtime_fact_snapshot, dict):
            status_counts = runtime_fact_snapshot.get('workflow_status_counts')
            if isinstance(status_counts, dict):
                running_workflows = int(status_counts.get('Running', 0) or 0)
        if running_workflows == 0:
            status_counts = runtime_fact_summary.get('workflow_status_counts')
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


def _read_runtime_rows(
    path: Path,
    *,
    max_rows: int,
) -> Tuple[List[Dict[str, object]], Dict[str, object]]:
    """Read Temporal runtime facts from chronicle first, then runtime fact fallback."""
    return chronicle_runtime.resolve_runtime_fact_rows(
        root=repo_root(),
        runtime='temporal',
        fallback_path=path,
        max_rows=max_rows,
        fallback_loader=_read_runtime_fact_fallback_rows,
        fallback_source='runtime_fact',
    )


def _read_runtime_fact_fallback_rows(path: Path, max_rows: int) -> List[Dict[str, object]]:
    """Read legacy runtime fact JSONL rows."""
    return temporal_domain.load_runtime_fact_rows(
        path=path,
        max_rows=max_rows,
        read_lines_fn=read_lines,
    )


def _read_json(path: Path) -> object:
    """Read JSON object from path."""
    if not path.exists():
        return {}
    try:
        return _parse_json(read_text(path, encoding='utf-8'))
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
