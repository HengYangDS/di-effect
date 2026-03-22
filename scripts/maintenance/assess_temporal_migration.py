"""Assess Temporal runtime readiness posture for Docker-first autonomy."""

# ============================================================================
# Imports
# ============================================================================

import json
import math
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_RUNTIME_DOCTOR_ALL_GATES_LIVE_JSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_SCHEDULER_RUNS_NDJSON
from di_effect_tooling.repo.autonomy_defaults import AUTONOMY_TEMPORAL_MIGRATION_ASSESSMENT_JSON
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.resolution import resolve_optional_repo_path
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_DEFAULTS = SimpleNamespace(
    report_path=AUTONOMY_TEMPORAL_MIGRATION_ASSESSMENT_JSON,
    doctor_report_path=AUTONOMY_RUNTIME_DOCTOR_ALL_GATES_LIVE_JSON,
    scheduler_runs_path=AUTONOMY_SCHEDULER_RUNS_NDJSON,
    require_multi_worker=False,
    require_workflow_replay=False,
    require_distributed_compensation=False,
    require_cross_service_durability=False,
    auto_signals=True,
    max_scheduler_samples=200,
    minimum_events_for_auto_signal=20,
    failure_rate_threshold=0.20,
    p95_duration_seconds_threshold=600.0,
    minimum_failure_events_for_compensation=3,
    minimum_distinct_failing_jobs=2,
    minimum_positive_signals=2,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Assess Temporal migration suitability using runtime health and capability signals.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    report_path: str = typer.Option(_DEFAULTS.report_path, '--report-path'),
    doctor_report_path: str = typer.Option(
        _DEFAULTS.doctor_report_path,
        '--doctor-report-path',
        help='Path to runtime doctor report used as migration safety precondition.',
    ),
    scheduler_runs_path: str = typer.Option(
        _DEFAULTS.scheduler_runs_path,
        '--scheduler-runs-path',
        help='Path to scheduler_runs.jsonl used for automatic signal detection.',
    ),
    require_multi_worker: bool = typer.Option(
        _DEFAULTS.require_multi_worker,
        '--require-multi-worker/--single-worker-ok',
    ),
    require_workflow_replay: bool = typer.Option(
        _DEFAULTS.require_workflow_replay,
        '--require-workflow-replay/--replay-not-required',
    ),
    require_distributed_compensation: bool = typer.Option(
        _DEFAULTS.require_distributed_compensation,
        '--require-distributed-compensation/--distributed-compensation-not-required',
    ),
    require_cross_service_durability: bool = typer.Option(
        _DEFAULTS.require_cross_service_durability,
        '--require-cross-service-durability/--cross-service-durability-not-required',
    ),
    auto_signals: bool = typer.Option(
        _DEFAULTS.auto_signals,
        '--auto-signals/--manual-signals-only',
    ),
    max_scheduler_samples: int = typer.Option(
        _DEFAULTS.max_scheduler_samples,
        '--max-scheduler-samples',
        min=1,
    ),
    minimum_events_for_auto_signal: int = typer.Option(
        _DEFAULTS.minimum_events_for_auto_signal,
        '--minimum-events-for-auto-signal',
        min=1,
    ),
    failure_rate_threshold: float = typer.Option(
        _DEFAULTS.failure_rate_threshold,
        '--failure-rate-threshold',
        min=0.0,
        max=1.0,
    ),
    p95_duration_seconds_threshold: float = typer.Option(
        _DEFAULTS.p95_duration_seconds_threshold,
        '--p95-duration-seconds-threshold',
        min=1.0,
    ),
    minimum_failure_events_for_compensation: int = typer.Option(
        _DEFAULTS.minimum_failure_events_for_compensation,
        '--minimum-failure-events-for-compensation',
        min=1,
    ),
    minimum_distinct_failing_jobs: int = typer.Option(
        _DEFAULTS.minimum_distinct_failing_jobs,
        '--minimum-distinct-failing-jobs',
        min=1,
    ),
    minimum_positive_signals: int = typer.Option(
        _DEFAULTS.minimum_positive_signals,
        '--minimum-positive-signals',
        min=1,
        max=4,
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run Temporal migration suitability assessment."""
    args = SimpleNamespace(
        report_path=report_path,
        doctor_report_path=doctor_report_path,
        scheduler_runs_path=scheduler_runs_path,
        require_multi_worker=require_multi_worker,
        require_workflow_replay=require_workflow_replay,
        require_distributed_compensation=require_distributed_compensation,
        require_cross_service_durability=require_cross_service_durability,
        auto_signals=auto_signals,
        max_scheduler_samples=max_scheduler_samples,
        minimum_events_for_auto_signal=minimum_events_for_auto_signal,
        failure_rate_threshold=failure_rate_threshold,
        p95_duration_seconds_threshold=p95_duration_seconds_threshold,
        minimum_failure_events_for_compensation=minimum_failure_events_for_compensation,
        minimum_distinct_failing_jobs=minimum_distinct_failing_jobs,
        minimum_positive_signals=minimum_positive_signals,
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
    """Assess Temporal migration suitability and write report."""
    root = repo_root()
    report_path = resolve_repo_path(root, str(args.report_path))
    doctor_report_path = resolve_optional_repo_path(root, str(args.doctor_report_path))
    scheduler_runs_path = resolve_optional_repo_path(
        root, str(getattr(args, 'scheduler_runs_path', ''))
    )
    doctor_state = _load_doctor_state(doctor_report_path)
    scheduler_metrics = _load_scheduler_metrics(
        scheduler_runs_path,
        max_samples=int(getattr(args, 'max_scheduler_samples', _DEFAULTS.max_scheduler_samples)),
    )

    manual_signals = {
        'require_multi_worker': bool(args.require_multi_worker),
        'require_workflow_replay': bool(args.require_workflow_replay),
        'require_distributed_compensation': bool(args.require_distributed_compensation),
        'require_cross_service_durability': bool(args.require_cross_service_durability),
    }
    auto_signal_detection = bool(getattr(args, 'auto_signals', _DEFAULTS.auto_signals))
    auto_signals = _detect_auto_signals(
        metrics=scheduler_metrics,
        minimum_events=int(
            getattr(
                args, 'minimum_events_for_auto_signal', _DEFAULTS.minimum_events_for_auto_signal
            )
        ),
        failure_rate_threshold=float(
            getattr(args, 'failure_rate_threshold', _DEFAULTS.failure_rate_threshold)
        ),
        p95_duration_threshold=float(
            getattr(
                args,
                'p95_duration_seconds_threshold',
                _DEFAULTS.p95_duration_seconds_threshold,
            )
        ),
        minimum_failure_events_for_compensation=int(
            getattr(
                args,
                'minimum_failure_events_for_compensation',
                _DEFAULTS.minimum_failure_events_for_compensation,
            )
        ),
        minimum_distinct_failing_jobs=int(
            getattr(
                args,
                'minimum_distinct_failing_jobs',
                _DEFAULTS.minimum_distinct_failing_jobs,
            )
        ),
    )
    if not auto_signal_detection:
        auto_signals = dict.fromkeys(manual_signals, False)

    signals = {
        name: bool(manual_signals.get(name)) or bool(auto_signals.get(name))
        for name in manual_signals
    }
    signal_sources = {
        name: _signal_sources(
            manual=bool(manual_signals.get(name)),
            auto=bool(auto_signals.get(name)),
        )
        for name in manual_signals
    }
    positive_signals = [name for name, enabled in signals.items() if enabled]
    threshold = int(args.minimum_positive_signals)
    score = len(positive_signals)
    threshold_met = score >= threshold
    doctor_ready = bool(doctor_state.get('ready'))

    recommendation = (
        'temporal_ready' if doctor_ready and threshold_met else 'temporal_hardening_required'
    )
    reasons = []
    if not doctor_ready:
        reasons.append('runtime_doctor_not_ready')
    if not threshold_met:
        reasons.append('insufficient_temporal_signals')

    payload = {
        'generated_at': _utc_now(),
        'doctor_report_path': str(doctor_report_path) if doctor_report_path is not None else '',
        'scheduler_runs_path': str(scheduler_runs_path) if scheduler_runs_path is not None else '',
        'doctor_state': doctor_state,
        'scheduler_metrics': scheduler_metrics,
        'manual_signals': manual_signals,
        'auto_signals_enabled': auto_signal_detection,
        'auto_signals': auto_signals,
        'signals': signals,
        'signal_sources': signal_sources,
        'positive_signals': positive_signals,
        'positive_signal_count': score,
        'minimum_positive_signals': threshold,
        'threshold_met': threshold_met,
        'recommendation': recommendation,
        'ready_for_temporal_scale': bool(recommendation == 'temporal_ready'),
        'migrate_now': bool(recommendation == 'temporal_ready'),
        'reasons': reasons,
        'next_phase': (
            'operate_temporal' if recommendation == 'temporal_ready' else 'temporal_hardening'
        ),
    }
    _write_json(report_path, payload)
    emit_line(
        'Temporal readiness assessment: recommendation={0} score={1}/{2} doctor_ready={3}'.format(
            recommendation,
            score,
            threshold,
            doctor_ready,
        )
    )
    return 0 if doctor_ready else 2


def _load_doctor_state(path: Optional[Path]) -> Dict[str, object]:
    """Load runtime doctor report and evaluate readiness precondition."""
    if path is None:
        return {
            'ready': False,
            'reason': 'doctor_report_path_empty',
            'exit_code': 1,
        }
    if not path.exists():
        return {
            'ready': False,
            'reason': 'doctor_report_missing',
            'exit_code': 1,
            'path': str(path),
        }
    payload = _read_json(path)
    if not isinstance(payload, dict):
        return {
            'ready': False,
            'reason': 'doctor_report_invalid',
            'exit_code': 1,
            'path': str(path),
        }
    docker_status = payload.get('docker_status')
    if not isinstance(docker_status, dict):
        docker_status = {}
    ready = (
        int(payload.get('exit_code', 1)) == 0
        and bool(docker_status.get('all_required_running'))
        and bool(docker_status.get('all_required_healthy'))
    )
    return {
        'ready': ready,
        'reason': '' if ready else 'doctor_requirements_failed',
        'exit_code': int(payload.get('exit_code', 1)),
        'all_required_running': bool(docker_status.get('all_required_running')),
        'all_required_healthy': bool(docker_status.get('all_required_healthy')),
        'issues': list(payload.get('issues') or []),
    }


def _load_scheduler_metrics(path: Optional[Path], *, max_samples: int) -> Dict[str, object]:
    """Load scheduler run metrics from JSONL journal."""
    if path is None:
        return {'available': False, 'reason': 'scheduler_runs_path_empty'}
    if not path.exists():
        return {'available': False, 'reason': 'scheduler_runs_missing', 'path': str(path)}

    try:
        raw_lines = path.read_text(encoding='utf-8').splitlines()
    except OSError:
        return {'available': False, 'reason': 'scheduler_runs_read_failed', 'path': str(path)}

    lines = [line for line in raw_lines if line.strip()]
    if not lines:
        return {
            'available': True,
            'path': str(path),
            'records_total': 0,
            'considered_records': 0,
            'skipped_records': 0,
            'failure_count': 0,
            'failure_rate': 0.0,
            'distinct_job_count': 0,
            'distinct_failing_jobs': 0,
            'p95_duration_seconds': 0.0,
            'max_duration_seconds': 0.0,
        }

    sample_lines = lines[-int(max_samples) :]
    records: List[Dict[str, object]] = []
    for line in sample_lines:
        try:
            payload = json.loads(line)
        except ValueError:
            continue
        if isinstance(payload, dict):
            records.append(payload)

    skipped = [
        row
        for row in records
        if str(row.get('status') or '').strip().lower() == 'skipped_circuit_open'
    ]
    considered = [
        row
        for row in records
        if str(row.get('status') or '').strip().lower() != 'skipped_circuit_open'
    ]
    failures = [row for row in considered if int(row.get('exit_code', 0)) != 0]

    job_names = {
        str(row.get('name') or '').strip()
        for row in considered
        if str(row.get('name') or '').strip()
    }
    failing_job_names = {
        str(row.get('name') or '').strip() for row in failures if str(row.get('name') or '').strip()
    }
    durations = _extract_durations(considered)
    return {
        'available': True,
        'path': str(path),
        'records_total': len(records),
        'considered_records': len(considered),
        'skipped_records': len(skipped),
        'failure_count': len(failures),
        'failure_rate': _ratio(len(failures), len(considered)),
        'distinct_job_count': len(job_names),
        'distinct_failing_jobs': len(failing_job_names),
        'p95_duration_seconds': _percentile(durations, percentile=95.0),
        'max_duration_seconds': max(durations) if durations else 0.0,
    }


def _extract_durations(records: List[Dict[str, object]]) -> List[float]:
    """Extract per-record durations from started/finished timestamps."""
    durations: List[float] = []
    for row in records:
        started_raw = str(row.get('started_at') or '').strip()
        finished_raw = str(row.get('finished_at') or '').strip()
        started = _parse_utc(started_raw)
        finished = _parse_utc(finished_raw)
        if started is None or finished is None:
            continue
        seconds = (finished - started).total_seconds()
        if seconds >= 0:
            durations.append(float(seconds))
    return durations


def _parse_utc(value: str) -> Optional[datetime]:
    """Parse UTC timestamp produced by scheduler reports."""
    if not value:
        return None
    try:
        return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _ratio(numerator: int, denominator: int) -> float:
    """Return safe ratio."""
    if denominator <= 0:
        return 0.0
    return float(numerator) / float(denominator)


def _percentile(values: List[float], *, percentile: float) -> float:
    """Return nearest-rank percentile for non-empty list."""
    if not values:
        return 0.0
    ordered = sorted(float(value) for value in values)
    rank = max(1, math.ceil((float(percentile) / 100.0) * len(ordered)))
    return float(ordered[rank - 1])


def _detect_auto_signals(
    *,
    metrics: Dict[str, object],
    minimum_events: int,
    failure_rate_threshold: float,
    p95_duration_threshold: float,
    minimum_failure_events_for_compensation: int,
    minimum_distinct_failing_jobs: int,
) -> Dict[str, bool]:
    """Detect Temporal migration signals from scheduler metrics."""
    defaults = {
        'require_multi_worker': False,
        'require_workflow_replay': False,
        'require_distributed_compensation': False,
        'require_cross_service_durability': False,
    }
    if not bool(metrics.get('available')):
        return defaults
    considered = int(metrics.get('considered_records', 0))
    if considered < int(minimum_events):
        return defaults

    p95_duration = float(metrics.get('p95_duration_seconds', 0.0))
    failure_rate = float(metrics.get('failure_rate', 0.0))
    failure_count = int(metrics.get('failure_count', 0))
    distinct_failing_jobs = int(metrics.get('distinct_failing_jobs', 0))
    distinct_jobs = int(metrics.get('distinct_job_count', 0))

    return {
        'require_multi_worker': p95_duration >= float(p95_duration_threshold),
        'require_workflow_replay': failure_rate >= float(failure_rate_threshold),
        'require_distributed_compensation': (
            failure_count >= int(minimum_failure_events_for_compensation)
            and distinct_failing_jobs >= int(minimum_distinct_failing_jobs)
        ),
        'require_cross_service_durability': (
            distinct_jobs >= 3 and distinct_failing_jobs >= int(minimum_distinct_failing_jobs)
        ),
    }


def _signal_sources(*, manual: bool, auto: bool) -> List[str]:
    """Build source tags for one migration signal."""
    sources: List[str] = []
    if manual:
        sources.append('manual')
    if auto:
        sources.append('auto')
    return sources


def _read_json(path: Path) -> object:
    """Read JSON file with defensive fallback."""
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


def _utc_now() -> str:
    """Return UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
