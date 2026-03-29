"""Learn refactor opportunity scoring weights from control-plane outcomes."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_HISTORY_OPPORTUNITIES_GLOB
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITIES_JSON
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITY_WEIGHTS_JSON
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.jsonio import load_json_object
from di_effect_tooling.workflow.jsonio import load_jsonl_objects
from di_effect_tooling.workflow.jsonio import utc_now_timestamp
from di_effect_tooling.workflow.telemetry import parse_float
from di_effect_tooling.workflow.telemetry import parse_int
from di_effect_tooling.workflow.telemetry import parse_utc_timestamp

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

WINDOW_DAYS_DEFAULT = 56
PROFILE_DEFAULT = 'unattended'
EVENTS_PATH_DEFAULT = 'var/tools/agents/events.log'
OPPORTUNITIES_JSON_DEFAULT = REFACTOR_OPPORTUNITIES_JSON
OPPORTUNITIES_HISTORY_GLOB_DEFAULT = REFACTOR_HISTORY_OPPORTUNITIES_GLOB
OUTPUT_JSON_DEFAULT = REFACTOR_OPPORTUNITY_WEIGHTS_JSON
TASK_PREFIX = 'refactor-'
OPEN_STATUSES = {'now', 'next', 'blocked'}

PROFILE_PRESETS: Dict[str, Dict[str, object]] = {
    'interactive': {
        'target_completion': 0.72,
        'min_samples': 2,
        'signal_step': 0.10,
        'domain_step': 0.10,
        'max_signal_delta': 0.10,
        'max_domain_delta': 0.10,
    },
    'supervised': {
        'target_completion': 0.76,
        'min_samples': 3,
        'signal_step': 0.05,
        'domain_step': 0.07,
        'max_signal_delta': 0.07,
        'max_domain_delta': 0.07,
    },
    'unattended': {
        'target_completion': 0.80,
        'min_samples': 4,
        'signal_step': 0.05,
        'domain_step': 0.05,
        'max_signal_delta': 0.05,
        'max_domain_delta': 0.05,
    },
}

DEFAULT_SIGNAL_WEIGHTS: Dict[str, float] = {
    'coverage_hotspot': 1.0,
    'cross_platform_regression': 1.0,
    'dry_duplicate_logic': 1.0,
    'event_churn': 1.0,
    'interface_fragmentation': 1.0,
    'ir_substrate_candidate': 1.0,
    'layer_boundary_violation': 1.0,
    'mece_fragmentation': 1.0,
    'module_size': 1.0,
    'quality_gate_failures': 1.0,
    'reexport_shim_surface': 1.0,
    'rust_offload_candidate': 1.0,
    'semantic_clone_cluster': 1.0,
    'solid_srp_breach': 1.0,
    'ssot_shadow_surface': 1.0,
    'style_drift': 1.0,
}

DEFAULT_SCORING: Dict[str, object] = {
    'signal_weights': dict(DEFAULT_SIGNAL_WEIGHTS),
    'domain_multipliers': {},
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Tune refactor opportunity scoring weights from control-plane outcomes.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    events_path: str = typer.Option(
        EVENTS_PATH_DEFAULT,
        '--events-path',
        help='Control-plane events log path (JSONL).',
    ),
    opportunities_json: str = typer.Option(
        OPPORTUNITIES_JSON_DEFAULT,
        '--opportunities-json',
        help='Latest refactor opportunities report JSON.',
    ),
    opportunities_history_glob: str = typer.Option(
        OPPORTUNITIES_HISTORY_GLOB_DEFAULT,
        '--opportunities-history-glob',
        help='Glob for historical refactor opportunity snapshots.',
    ),
    output_json: str = typer.Option(
        OUTPUT_JSON_DEFAULT,
        '--output-json',
        help='Learned scoring weights output path.',
    ),
    window_days: int = typer.Option(
        WINDOW_DAYS_DEFAULT,
        '--window-days',
        help='Lookback window used for tuning.',
    ),
    profile: str = typer.Option(
        PROFILE_DEFAULT,
        '--profile',
        help='Tuning profile: interactive, supervised, or unattended.',
    ),
    target_completion: Optional[float] = typer.Option(
        None,
        '--target-completion',
        help='Target completion rate override (0-1).',
    ),
    min_samples: Optional[int] = typer.Option(
        None,
        '--min-samples',
        help='Minimum sample count override.',
    ),
    signal_step: Optional[float] = typer.Option(
        None,
        '--signal-step',
        help='Per-run adjustment step for signal weights.',
    ),
    domain_step: Optional[float] = typer.Option(
        None,
        '--domain-step',
        help='Per-run adjustment step for domain multipliers.',
    ),
    max_signal_delta: Optional[float] = typer.Option(
        None,
        '--max-signal-delta',
        help='Maximum per-run drift for signal weights.',
    ),
    max_domain_delta: Optional[float] = typer.Option(
        None,
        '--max-domain-delta',
        help='Maximum per-run drift for domain multipliers.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run refactor scoring-weight tuning."""
    args = SimpleNamespace(
        events_path=events_path,
        opportunities_json=opportunities_json,
        opportunities_history_glob=opportunities_history_glob,
        output_json=output_json,
        window_days=window_days,
        profile=profile,
        target_completion=target_completion,
        min_samples=min_samples,
        signal_step=signal_step,
        domain_step=domain_step,
        max_signal_delta=max_signal_delta,
        max_domain_delta=max_domain_delta,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    if args.window_days < 7:
        raise typer.BadParameter('window-days must be >= 7')
    resolved = _resolve_profile(args)
    return _run(resolved)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute tuning and write learned scoring profile."""
    root = repo_root()
    events_path = root / args.events_path
    opportunities_json_path = root / args.opportunities_json
    output_path = root / args.output_json
    metadata = _collect_task_metadata(
        root=root,
        latest_report_path=opportunities_json_path,
        history_glob=args.opportunities_history_glob,
        window_days=args.window_days,
    )
    metrics = _collect_metrics(
        rows=_load_jsonl(events_path),
        metadata=metadata,
        window_days=args.window_days,
    )
    previous_scoring, has_previous = _load_previous_scoring(output_path)
    baseline = previous_scoring if has_previous else _normalize_scoring(DEFAULT_SCORING)
    candidate_scoring, adjustments = _tune_scoring(
        metrics=metrics,
        baseline_scoring=baseline,
        target_completion=args.target_completion,
        min_samples=args.min_samples,
        signal_step=args.signal_step,
        domain_step=args.domain_step,
    )
    scoring, drift_guard_adjustments = _apply_drift_guard(
        scoring=candidate_scoring,
        previous_scoring=baseline,
        max_signal_delta=args.max_signal_delta,
        max_domain_delta=args.max_domain_delta,
    )
    payload = {
        'generated_at': _utc_now(),
        'window_days': args.window_days,
        'profile': args.profile,
        'target_completion': args.target_completion,
        'min_samples': args.min_samples,
        'signal_step': args.signal_step,
        'domain_step': args.domain_step,
        'max_signal_delta': args.max_signal_delta,
        'max_domain_delta': args.max_domain_delta,
        'inputs': {
            'events_path': str(events_path),
            'opportunities_json': str(opportunities_json_path),
            'opportunities_history_glob': args.opportunities_history_glob,
        },
        'metrics': metrics,
        'baseline_scoring': _normalize_scoring(DEFAULT_SCORING),
        'previous_scoring': baseline if has_previous else None,
        'scoring_candidate': candidate_scoring,
        'scoring': scoring,
        'adjustments': adjustments,
        'drift_guard_adjustments': drift_guard_adjustments,
    }
    _write_json(output_path, payload)
    _write_history(output_path, payload)
    emit_line(
        'Refactor opportunity weights tuned: profile={0}, samples={1}, adjustments={2}, output={3}'.format(
            args.profile,
            int(metrics.get('overall', {}).get('samples', 0)),
            len(adjustments) + len(drift_guard_adjustments),
            output_path,
        )
    )
    return 0


def _resolve_profile(args: SimpleNamespace) -> SimpleNamespace:
    """Resolve profile defaults with explicit CLI overrides."""
    defaults = _profile_defaults(str(args.profile))
    target_completion = (
        float(args.target_completion)
        if args.target_completion is not None
        else float(defaults['target_completion'])
    )
    min_samples = (
        int(args.min_samples) if args.min_samples is not None else int(defaults['min_samples'])
    )
    signal_step = (
        float(args.signal_step) if args.signal_step is not None else float(defaults['signal_step'])
    )
    domain_step = (
        float(args.domain_step) if args.domain_step is not None else float(defaults['domain_step'])
    )
    max_signal_delta = (
        float(args.max_signal_delta)
        if args.max_signal_delta is not None
        else float(defaults['max_signal_delta'])
    )
    max_domain_delta = (
        float(args.max_domain_delta)
        if args.max_domain_delta is not None
        else float(defaults['max_domain_delta'])
    )
    if target_completion <= 0.0 or target_completion > 1.0:
        raise typer.BadParameter('target-completion must be between 0 and 1')
    if min_samples < 1:
        raise typer.BadParameter('min-samples must be >= 1')
    if signal_step <= 0.0 or signal_step > 0.25:
        raise typer.BadParameter('signal-step must be between 0 and 0.25')
    if domain_step <= 0.0 or domain_step > 0.25:
        raise typer.BadParameter('domain-step must be between 0 and 0.25')
    if max_signal_delta < 0.0 or max_signal_delta > 0.50:
        raise typer.BadParameter('max-signal-delta must be between 0 and 0.50')
    if max_domain_delta < 0.0 or max_domain_delta > 0.50:
        raise typer.BadParameter('max-domain-delta must be between 0 and 0.50')
    return SimpleNamespace(
        events_path=args.events_path,
        opportunities_json=args.opportunities_json,
        opportunities_history_glob=args.opportunities_history_glob,
        output_json=args.output_json,
        window_days=args.window_days,
        profile=str(args.profile),
        target_completion=target_completion,
        min_samples=min_samples,
        signal_step=signal_step,
        domain_step=domain_step,
        max_signal_delta=max_signal_delta,
        max_domain_delta=max_domain_delta,
    )


def _profile_defaults(profile: str) -> Dict[str, object]:
    """Return tuning preset for the requested profile."""
    if profile not in PROFILE_PRESETS:
        raise typer.BadParameter('profile must be interactive, supervised, or unattended')
    return PROFILE_PRESETS[profile]


def _collect_task_metadata(
    *,
    root: Path,
    latest_report_path: Path,
    history_glob: str,
    window_days: int,
) -> Dict[str, Dict[str, object]]:
    """Build task_id -> {domain, signals} metadata from opportunity history."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    paths: List[Path] = []
    if latest_report_path.exists():
        paths.append(latest_report_path)
    paths.extend(sorted(root.glob(history_glob)))
    metadata: Dict[str, Dict[str, object]] = {}
    for path in paths:
        payload = _load_json(path)
        generated_at = _parse_ts(str(payload.get('generated_at') or ''))
        if generated_at is not None and generated_at < cutoff:
            continue
        rows = payload.get('opportunities')
        if not isinstance(rows, list):
            continue
        for item in rows:
            if not isinstance(item, dict):
                continue
            task_id = _task_id_for_opportunity(item)
            metadata[task_id] = {
                'domain': str(item.get('domain') or ''),
                'signals': [
                    str(name)
                    for name in item.get('signals', [])
                    if isinstance(name, str) and str(name).strip()
                ],
            }
    return metadata


def _collect_metrics(
    *,
    rows: Iterable[Dict[str, object]],
    metadata: Dict[str, Dict[str, object]],
    window_days: int,
) -> Dict[str, object]:
    """Collect overall, per-signal, and per-domain outcome metrics."""
    ordered = sorted(
        [row for row in rows if isinstance(row, dict)],
        key=lambda row: _parse_ts(str(row.get('ts') or '')) or _epoch(),
    )
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    task_status: Dict[str, str] = {}
    touched: Dict[str, bool] = {}
    completed: Dict[str, bool] = {}
    reopened: Dict[str, int] = {}
    for row in ordered:
        task_id = str(row.get('task_id') or '')
        if not task_id.startswith(TASK_PREFIX):
            continue
        if task_id not in metadata:
            continue
        when = _parse_ts(str(row.get('ts') or ''))
        if when is None or when < cutoff:
            continue
        touched[task_id] = True
        next_status = _status_from_event(row)
        if not next_status:
            continue
        previous = task_status.get(task_id, '')
        if previous != 'done' and next_status == 'done':
            completed[task_id] = True
        if previous == 'done' and next_status in OPEN_STATUSES:
            reopened[task_id] = int(reopened.get(task_id) or 0) + 1
        task_status[task_id] = next_status
    overall = {'samples': 0, 'completed': 0, 'reopened': 0}
    by_signal: Dict[str, Dict[str, int]] = {}
    by_domain: Dict[str, Dict[str, int]] = {}
    for task_id in sorted(touched):
        task_meta = metadata.get(task_id) or {}
        domain = str(task_meta.get('domain') or 'feature-delivery')
        signals = task_meta.get('signals')
        normalized_signals = list(signals) if isinstance(signals, list) and signals else ['unknown']
        task_completed = bool(completed.get(task_id))
        task_reopened = int(reopened.get(task_id) or 0)
        overall['samples'] += 1
        overall['completed'] += int(task_completed)
        overall['reopened'] += task_reopened
        domain_bucket = _ensure_metric_bucket(by_domain, domain)
        domain_bucket['samples'] += 1
        domain_bucket['completed'] += int(task_completed)
        domain_bucket['reopened'] += task_reopened
        for signal_name in normalized_signals:
            signal_bucket = _ensure_metric_bucket(by_signal, str(signal_name))
            signal_bucket['samples'] += 1
            signal_bucket['completed'] += int(task_completed)
            signal_bucket['reopened'] += task_reopened
    return {
        'overall': _finalize_metric_bucket(overall),
        'by_signal': {
            key: _finalize_metric_bucket(bucket)
            for key, bucket in sorted(by_signal.items(), key=lambda item: item[0])
        },
        'by_domain': {
            key: _finalize_metric_bucket(bucket)
            for key, bucket in sorted(by_domain.items(), key=lambda item: item[0])
        },
    }


def _tune_scoring(
    *,
    metrics: Dict[str, object],
    baseline_scoring: Dict[str, object],
    target_completion: float,
    min_samples: int,
    signal_step: float,
    domain_step: float,
) -> Tuple[Dict[str, object], List[Dict[str, object]]]:
    """Tune signal weights and domain multipliers from observed outcomes."""
    candidate = _normalize_scoring(baseline_scoring)
    adjustments: List[Dict[str, object]] = []
    signal_weights = dict(candidate.get('signal_weights') or {})
    for signal_name, bucket in sorted(
        _metric_map(metrics, 'by_signal').items(), key=lambda item: item[0]
    ):
        samples = int(bucket.get('samples') or 0)
        if samples < min_samples:
            continue
        current = float(signal_weights.get(signal_name, 1.0))
        updated = _adjust_weight(
            current=current,
            completion_rate=float(bucket.get('completion_rate') or 0.0),
            reopen_rate=float(bucket.get('reopen_rate') or 0.0),
            target_completion=target_completion,
            step=signal_step,
            minimum=0.50,
            maximum=2.00,
        )
        if abs(updated - current) < 1e-9:
            continue
        signal_weights[signal_name] = round(updated, 4)
        adjustments.append(
            {
                'kind': 'signal_weight',
                'signal': signal_name,
                'before': round(current, 4),
                'after': round(updated, 4),
                'samples': samples,
                'completion_rate': bucket.get('completion_rate'),
                'reopen_rate': bucket.get('reopen_rate'),
            }
        )
    domain_multipliers = dict(candidate.get('domain_multipliers') or {})
    for domain, bucket in sorted(
        _metric_map(metrics, 'by_domain').items(), key=lambda item: item[0]
    ):
        samples = int(bucket.get('samples') or 0)
        if samples < min_samples:
            continue
        current = float(domain_multipliers.get(domain, 1.0))
        updated = _adjust_weight(
            current=current,
            completion_rate=float(bucket.get('completion_rate') or 0.0),
            reopen_rate=float(bucket.get('reopen_rate') or 0.0),
            target_completion=target_completion,
            step=domain_step,
            minimum=0.70,
            maximum=1.50,
        )
        if abs(updated - current) < 1e-9:
            continue
        domain_multipliers[domain] = round(updated, 4)
        adjustments.append(
            {
                'kind': 'domain_multiplier',
                'domain': domain,
                'before': round(current, 4),
                'after': round(updated, 4),
                'samples': samples,
                'completion_rate': bucket.get('completion_rate'),
                'reopen_rate': bucket.get('reopen_rate'),
            }
        )
    candidate['signal_weights'] = signal_weights
    candidate['domain_multipliers'] = domain_multipliers
    return _normalize_scoring(candidate), adjustments


def _adjust_weight(  # noqa: PLR0913
    *,
    current: float,
    completion_rate: float,
    reopen_rate: float,
    target_completion: float,
    step: float,
    minimum: float,
    maximum: float,
) -> float:
    """Adjust one weight or multiplier from observed outcomes."""
    updated = current
    if completion_rate < target_completion or reopen_rate > 0.20:
        updated = current - step
    elif completion_rate >= min(0.98, target_completion + 0.08) and reopen_rate <= 0.05:
        updated = current + step
    return max(minimum, min(maximum, updated))


def _load_previous_scoring(path: Path) -> Tuple[Dict[str, object], bool]:
    """Load previous scoring output when present."""
    payload = _load_json(path)
    if not payload:
        return _normalize_scoring(DEFAULT_SCORING), False
    candidate = payload.get('scoring') if isinstance(payload.get('scoring'), dict) else payload
    if not isinstance(candidate, dict):
        return _normalize_scoring(DEFAULT_SCORING), False
    return _normalize_scoring(candidate), True


def _normalize_scoring(candidate: Dict[str, object]) -> Dict[str, object]:
    """Normalize scoring payload into bounded signal/domain weights."""
    normalized_signal_weights = dict(DEFAULT_SIGNAL_WEIGHTS)
    signal_weights = candidate.get('signal_weights')
    if isinstance(signal_weights, dict):
        for signal_name, raw in signal_weights.items():
            value = _safe_float(raw)
            if value is None:
                continue
            normalized_signal_weights[str(signal_name)] = round(max(0.50, min(2.00, value)), 4)
    domain_multipliers: Dict[str, float] = {}
    multipliers = candidate.get('domain_multipliers')
    if isinstance(multipliers, dict):
        for domain, raw in multipliers.items():
            value = _safe_float(raw)
            if value is None:
                continue
            domain_multipliers[str(domain)] = round(max(0.70, min(1.50, value)), 4)
    return {
        'signal_weights': dict(sorted(normalized_signal_weights.items(), key=lambda item: item[0])),
        'domain_multipliers': dict(sorted(domain_multipliers.items(), key=lambda item: item[0])),
    }


def _apply_drift_guard(
    *,
    scoring: Dict[str, object],
    previous_scoring: Dict[str, object],
    max_signal_delta: float,
    max_domain_delta: float,
) -> Tuple[Dict[str, object], List[Dict[str, object]]]:
    """Clamp scoring drift compared with previous output."""
    candidate = _normalize_scoring(scoring)
    baseline = _normalize_scoring(previous_scoring)
    guarded = _normalize_scoring(candidate)
    drift_adjustments: List[Dict[str, object]] = []
    signal_names = sorted(
        set((baseline.get('signal_weights') or {}).keys())
        | set((candidate.get('signal_weights') or {}).keys())
    )
    signal_weights = dict(guarded.get('signal_weights') or {})
    baseline_signal_weights = baseline.get('signal_weights') or {}
    candidate_signal_weights = candidate.get('signal_weights') or {}
    for signal_name in signal_names:
        previous_value = float(baseline_signal_weights.get(signal_name, 1.0))
        candidate_value = float(candidate_signal_weights.get(signal_name, 1.0))
        applied = max(
            previous_value - max_signal_delta,
            min(previous_value + max_signal_delta, candidate_value),
        )
        applied = round(max(0.50, min(2.00, applied)), 4)
        signal_weights[signal_name] = applied
        if abs(applied - candidate_value) >= 1e-9:
            drift_adjustments.append(
                {
                    'kind': 'signal_weight',
                    'signal': signal_name,
                    'before': round(candidate_value, 4),
                    'after': applied,
                    'baseline': round(previous_value, 4),
                }
            )
    domain_names = sorted(
        set((baseline.get('domain_multipliers') or {}).keys())
        | set((candidate.get('domain_multipliers') or {}).keys())
    )
    domain_multipliers = dict(guarded.get('domain_multipliers') or {})
    baseline_domain_multipliers = baseline.get('domain_multipliers') or {}
    candidate_domain_multipliers = candidate.get('domain_multipliers') or {}
    for domain in domain_names:
        previous_value = float(baseline_domain_multipliers.get(domain, 1.0))
        candidate_value = float(candidate_domain_multipliers.get(domain, 1.0))
        applied = max(
            previous_value - max_domain_delta,
            min(previous_value + max_domain_delta, candidate_value),
        )
        applied = round(max(0.70, min(1.50, applied)), 4)
        domain_multipliers[domain] = applied
        if abs(applied - candidate_value) >= 1e-9:
            drift_adjustments.append(
                {
                    'kind': 'domain_multiplier',
                    'domain': domain,
                    'before': round(candidate_value, 4),
                    'after': applied,
                    'baseline': round(previous_value, 4),
                }
            )
    guarded['signal_weights'] = dict(sorted(signal_weights.items(), key=lambda item: item[0]))
    guarded['domain_multipliers'] = dict(
        sorted(domain_multipliers.items(), key=lambda item: item[0])
    )
    return guarded, drift_adjustments


def _metric_map(payload: Dict[str, object], key: str) -> Dict[str, Dict[str, object]]:
    """Return metric bucket mapping from payload."""
    value = payload.get(key)
    return value if isinstance(value, dict) else {}


def _ensure_metric_bucket(mapping: Dict[str, Dict[str, int]], key: str) -> Dict[str, int]:
    """Return or create a mutable metrics bucket."""
    bucket = mapping.get(key)
    if bucket is None:
        bucket = {'samples': 0, 'completed': 0, 'reopened': 0}
        mapping[key] = bucket
    return bucket


def _finalize_metric_bucket(bucket: Dict[str, int]) -> Dict[str, object]:
    """Attach rate fields to a mutable metrics bucket."""
    samples = int(bucket.get('samples') or 0)
    completed = int(bucket.get('completed') or 0)
    reopened = int(bucket.get('reopened') or 0)
    return {
        'samples': samples,
        'completed': completed,
        'reopened': reopened,
        'completion_rate': round(completed / max(samples, 1), 4),
        'reopen_rate': round(reopened / max(completed, 1), 4),
    }


def _task_id_for_opportunity(opportunity: Dict[str, object]) -> str:
    """Build deterministic task id for a refactor opportunity."""
    explicit = str(opportunity.get('id') or '').strip()
    if explicit:
        return 'refactor-{0}'.format(explicit)
    key = str(opportunity.get('key') or opportunity.get('path') or opportunity.get('domain') or '')
    return 'refactor-{0}'.format(_sha1(key)[:12])


def _status_from_event(row: Dict[str, object]) -> str:
    """Extract normalized status transition from event row."""
    event_type = str(row.get('type') or '')
    if event_type == 'claim':
        return 'now'
    status = str(row.get('status') or '').strip()
    if status:
        return status
    payload = row.get('payload')
    if isinstance(payload, dict):
        nested_status = str(payload.get('status') or '').strip()
        if nested_status:
            return nested_status
    return ''


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write JSON payload to path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )


def _write_history(path: Path, payload: Dict[str, object]) -> None:
    """Write timestamped history snapshot beside the latest report."""
    history_dir = path.parent / 'history'
    history_dir.mkdir(parents=True, exist_ok=True)
    history_path = history_dir / 'opportunity_weights_{0}.json'.format(
        datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    )
    history_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )


def _load_json(path: Path) -> Dict[str, object]:
    """Load JSON object from disk safely."""
    return load_json_object(path)


def _load_jsonl(path: Path) -> List[Dict[str, object]]:
    """Load JSONL rows from disk."""
    return load_jsonl_objects(path)


def _safe_float(raw: object) -> Optional[float]:
    """Parse float safely."""
    return parse_float(raw)


def _safe_int(raw: object) -> Optional[int]:
    """Parse int safely."""
    return parse_int(raw)


def _parse_ts(value: str) -> Optional[datetime]:
    """Parse UTC timestamp from telemetry rows."""
    return parse_utc_timestamp(value)


def _epoch() -> datetime:
    """Return a stable low timestamp for sorting fallbacks."""
    return datetime.min.replace(tzinfo=timezone.utc)


def _utc_now() -> str:
    """Return current UTC timestamp."""
    return utc_now_timestamp()


def _sha1(value: str) -> str:
    """Return SHA1 hex digest for deterministic task ids."""
    import hashlib

    return hashlib.sha1(value.encode('utf-8')).hexdigest()


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
