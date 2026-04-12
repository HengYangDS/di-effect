"""Tune refactor opportunity sync thresholds from historical outcomes."""

# ============================================================================
# Imports
# ============================================================================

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

from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.artifact_io import load_artifact_mapping
from di_effect_tooling.repo.artifact_io import write_history_snapshot
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.chronicle_runtime import CHRONICLE_PATH_DEFAULT
from di_effect_tooling.repo.chronicle_runtime import event_status
from di_effect_tooling.repo.chronicle_runtime import event_task_id
from di_effect_tooling.repo.chronicle_runtime import event_timestamp
from di_effect_tooling.repo.chronicle_runtime import resolve_chronicle_rows
from di_effect_tooling.repo.chronicle_runtime import serialize_chronicle_input_resolution
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_HISTORY_OPPORTUNITIES_GLOB
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITIES_JSON
from di_effect_tooling.repo.opportunity_defaults import REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.coercion import parse_float
from di_effect_tooling.workflow.coercion import parse_int
from di_effect_tooling.workflow.coercion import parse_utc_timestamp
from di_effect_tooling.workflow.jsonio import utc_now_timestamp
from scripts.maintenance import refactor_opportunity_scoring as opportunity_scoring

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

WINDOW_DAYS_DEFAULT = 56
PROFILE_DEFAULT = 'unattended'
OPPORTUNITIES_JSON_DEFAULT = REFACTOR_OPPORTUNITIES_JSON
OPPORTUNITIES_HISTORY_GLOB_DEFAULT = REFACTOR_HISTORY_OPPORTUNITIES_GLOB
OUTPUT_JSON_DEFAULT = REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON
TASK_PREFIX = 'refactor-'
OPEN_STATUSES = {'now', 'next', 'blocked'}
APPLY_MODES = {'full', 'canary'}

DEFAULT_THRESHOLDS: Dict[str, object] = {
    'score_threshold': 24,
    'reactivate_threshold': 36,
    'max_actions': 4,
    'min_priority': 2,
    'min_utility_score': 18.0,
    'apply_mode': 'full',
    'canary_create_limit': 1,
    'destructive_create_limit': 1,
}

PROFILE_PRESETS: Dict[str, Dict[str, object]] = {
    'interactive': {
        'target_success': 0.68,
        'target_volume': 0.40,
        'min_samples': 4,
        'max_score_delta': 4,
        'max_reactivate_delta': 4,
        'max_actions_delta': 2,
        'max_priority_delta': 1,
        'max_utility_delta': 4.0,
    },
    'supervised': {
        'target_success': 0.74,
        'target_volume': 0.28,
        'min_samples': 6,
        'max_score_delta': 3,
        'max_reactivate_delta': 3,
        'max_actions_delta': 1,
        'max_priority_delta': 1,
        'max_utility_delta': 3.0,
    },
    'unattended': {
        'target_success': 0.80,
        'target_volume': 0.18,
        'min_samples': 8,
        'max_score_delta': 2,
        'max_reactivate_delta': 2,
        'max_actions_delta': 1,
        'max_priority_delta': 1,
        'max_utility_delta': 2.0,
    },
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Tune sync thresholds for refactor opportunity task automation.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    chronicle_path: str = typer.Option(
        CHRONICLE_PATH_DEFAULT,
        '--chronicle-path',
        help='Chronicle path (JSONL).',
    ),
    opportunities_json: str = typer.Option(
        OPPORTUNITIES_JSON_DEFAULT,
        '--opportunities-json',
        help='Latest opportunities report JSON.',
    ),
    opportunities_history_glob: str = typer.Option(
        OPPORTUNITIES_HISTORY_GLOB_DEFAULT,
        '--opportunities-history-glob',
        help='Glob for historical opportunities snapshots.',
    ),
    output_json: str = typer.Option(
        OUTPUT_JSON_DEFAULT,
        '--output-json',
        help='Output policy JSON path.',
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
    target_success: Optional[float] = typer.Option(
        None,
        '--target-success',
        help='Target mean outcome score (0-1).',
    ),
    target_volume: Optional[float] = typer.Option(
        None,
        '--target-volume',
        help='Target projected selection volume ratio (0-1).',
    ),
    min_samples: Optional[int] = typer.Option(
        None,
        '--min-samples',
        help='Minimum outcome sample count required for tuning.',
    ),
    max_score_delta: Optional[int] = typer.Option(
        None,
        '--max-score-delta',
        help='Maximum per-run change for score-threshold.',
    ),
    max_reactivate_delta: Optional[int] = typer.Option(
        None,
        '--max-reactivate-delta',
        help='Maximum per-run change for reactivate-threshold.',
    ),
    max_actions_delta: Optional[int] = typer.Option(
        None,
        '--max-actions-delta',
        help='Maximum per-run change for max-actions.',
    ),
    max_priority_delta: Optional[int] = typer.Option(
        None,
        '--max-priority-delta',
        help='Maximum per-run change for min-priority.',
    ),
    max_utility_delta: Optional[float] = typer.Option(
        None,
        '--max-utility-delta',
        help='Maximum per-run change for min-utility-score.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run threshold tuning and write policy output."""
    args = prepare_cli_args(
        ctx,
        chronicle_path=chronicle_path,
        opportunities_json=opportunities_json,
        opportunities_history_glob=opportunities_history_glob,
        output_json=output_json,
        window_days=window_days,
        profile=profile,
        target_success=target_success,
        target_volume=target_volume,
        min_samples=min_samples,
        max_score_delta=max_score_delta,
        max_reactivate_delta=max_reactivate_delta,
        max_actions_delta=max_actions_delta,
        max_priority_delta=max_priority_delta,
        max_utility_delta=max_utility_delta,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    if args.window_days < 14:
        raise typer.BadParameter('window-days must be >= 14')
    resolved = _resolve_profile(args)
    return _run(resolved)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute tuning and write sync policy output."""
    root = repo_root()
    configured_chronicle_path = root / args.chronicle_path
    rows, chronicle_resolution = resolve_chronicle_rows(
        root=root,
        configured_path=configured_chronicle_path,
        task_prefix=TASK_PREFIX,
    )
    chronicle_path = Path(str(chronicle_resolution.get('path') or configured_chronicle_path))
    opportunities_json_path = root / args.opportunities_json
    output_path = root / args.output_json
    metadata = _collect_task_metadata(
        root=root,
        latest_report_path=opportunities_json_path,
        history_glob=args.opportunities_history_glob,
        window_days=args.window_days,
    )
    outcome_samples = _collect_outcome_samples(
        rows=rows,
        metadata=metadata,
        window_days=args.window_days,
    )
    opportunity_pool = _collect_opportunity_pool(
        root=root,
        latest_path=opportunities_json_path,
        history_glob=args.opportunities_history_glob,
        window_days=args.window_days,
    )
    previous, has_previous = _load_previous_thresholds(output_path)
    baseline = previous if has_previous else _normalize_thresholds(DEFAULT_THRESHOLDS)
    candidate, tuning_metrics = _tune_thresholds(
        outcome_samples=outcome_samples,
        opportunity_pool=opportunity_pool,
        baseline=baseline,
        target_success=args.target_success,
        target_volume=args.target_volume,
        min_samples=args.min_samples,
    )
    thresholds, drift_guard_adjustments = _apply_drift_guard(
        thresholds=candidate,
        previous=baseline,
        max_score_delta=args.max_score_delta,
        max_reactivate_delta=args.max_reactivate_delta,
        max_actions_delta=args.max_actions_delta,
        max_priority_delta=args.max_priority_delta,
        max_utility_delta=args.max_utility_delta,
    )
    payload = {
        'generated_at': _utc_now(),
        'window_days': args.window_days,
        'profile': args.profile,
        'target_success': args.target_success,
        'target_volume': args.target_volume,
        'min_samples': args.min_samples,
        'max_score_delta': args.max_score_delta,
        'max_reactivate_delta': args.max_reactivate_delta,
        'max_actions_delta': args.max_actions_delta,
        'max_priority_delta': args.max_priority_delta,
        'max_utility_delta': args.max_utility_delta,
        'inputs': {
            'chronicle_path': str(chronicle_path),
            'chronicle_resolution': serialize_chronicle_input_resolution(chronicle_resolution),
            'opportunities_json': str(opportunities_json_path),
            'opportunities_history_glob': args.opportunities_history_glob,
        },
        'sample_metrics': {
            'outcome_samples': len(outcome_samples),
            'opportunity_pool_samples': len(opportunity_pool),
        },
        'baseline_thresholds': _normalize_thresholds(DEFAULT_THRESHOLDS),
        'previous_thresholds': baseline if has_previous else None,
        'thresholds_candidate': candidate,
        'thresholds': thresholds,
        'tuning_metrics': tuning_metrics,
        'drift_guard_adjustments': drift_guard_adjustments,
    }
    write_json_mapping(output_path, payload, ensure_parent=True)
    write_history_snapshot(
        output_path,
        payload,
        stem='opportunity_sync_policy',
    )
    emit_line(
        'Refactor sync policy tuned: profile={0}, outcomes={1}, pool={2}, output={3}'.format(
            args.profile,
            len(outcome_samples),
            len(opportunity_pool),
            output_path,
        )
    )
    return 0


def _resolve_profile(args: SimpleNamespace) -> SimpleNamespace:
    """Resolve profile defaults with explicit CLI overrides."""
    defaults = _profile_defaults(str(args.profile))
    target_success = (
        float(args.target_success)
        if args.target_success is not None
        else float(defaults['target_success'])
    )
    target_volume = (
        float(args.target_volume)
        if args.target_volume is not None
        else float(defaults['target_volume'])
    )
    min_samples = (
        int(args.min_samples) if args.min_samples is not None else int(defaults['min_samples'])
    )
    max_score_delta = (
        int(args.max_score_delta)
        if args.max_score_delta is not None
        else int(defaults['max_score_delta'])
    )
    max_reactivate_delta = (
        int(args.max_reactivate_delta)
        if args.max_reactivate_delta is not None
        else int(defaults['max_reactivate_delta'])
    )
    max_actions_delta = (
        int(args.max_actions_delta)
        if args.max_actions_delta is not None
        else int(defaults['max_actions_delta'])
    )
    max_priority_delta = (
        int(args.max_priority_delta)
        if args.max_priority_delta is not None
        else int(defaults['max_priority_delta'])
    )
    max_utility_delta = (
        float(args.max_utility_delta)
        if args.max_utility_delta is not None
        else float(defaults['max_utility_delta'])
    )
    if target_success <= 0.0 or target_success > 1.0:
        raise typer.BadParameter('target-success must be between 0 and 1')
    if target_volume <= 0.0 or target_volume > 1.0:
        raise typer.BadParameter('target-volume must be between 0 and 1')
    if min_samples < 1:
        raise typer.BadParameter('min-samples must be >= 1')
    if max_score_delta < 0 or max_reactivate_delta < 0 or max_actions_delta < 0:
        raise typer.BadParameter('delta values must be >= 0')
    if max_priority_delta < 0 or max_utility_delta < 0.0:
        raise typer.BadParameter('delta values must be >= 0')
    return SimpleNamespace(
        chronicle_path=args.chronicle_path,
        opportunities_json=args.opportunities_json,
        opportunities_history_glob=args.opportunities_history_glob,
        output_json=args.output_json,
        window_days=args.window_days,
        profile=str(args.profile),
        target_success=target_success,
        target_volume=target_volume,
        min_samples=min_samples,
        max_score_delta=max_score_delta,
        max_reactivate_delta=max_reactivate_delta,
        max_actions_delta=max_actions_delta,
        max_priority_delta=max_priority_delta,
        max_utility_delta=max_utility_delta,
    )


def _profile_defaults(profile: str) -> Dict[str, object]:
    """Return profile defaults for sync policy tuning."""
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
    """Build task_id -> opportunity features from opportunity history."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    paths: List[Path] = []
    if latest_report_path.exists():
        paths.append(latest_report_path)
    paths.extend(sorted(root.glob(history_glob)))
    metadata: Dict[str, Dict[str, object]] = {}
    for path in paths:
        payload = load_artifact_mapping(path)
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
            metadata_snapshot = opportunity_scoring.opportunity_task_kernel_metadata_snapshot(item)
            kernel_compaction = bool(metadata_snapshot.get('kernel_compaction_frontload', False))
            metadata[task_id] = {
                'score': int(item.get('score') or 0),
                'priority': _effective_priority(
                    item,
                    kernel_compaction=kernel_compaction,
                ),
                'utility_score': float(item.get('utility_score') or item.get('score') or 0.0),
                'destructive_candidate': bool(item.get('destructive_candidate', False)),
                'kernel_compaction_frontload': kernel_compaction,
                'promotion_ready': bool(item.get('promotion_ready', True)),
            }
    return metadata


def _collect_outcome_samples(
    *,
    rows: Iterable[Dict[str, object]],
    metadata: Dict[str, Dict[str, object]],
    window_days: int,
) -> List[Dict[str, object]]:
    """Collect threshold features and outcomes from control-plane events."""
    ordered = sorted(
        [row for row in rows if isinstance(row, dict)],
        key=lambda row: event_timestamp(row) or _epoch(),
    )
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    task_status: Dict[str, str] = {}
    task_touched: Dict[str, bool] = {}
    task_completed: Dict[str, bool] = {}
    task_reopened: Dict[str, int] = {}
    for row in ordered:
        task_id = event_task_id(row)
        if not task_id.startswith(TASK_PREFIX):
            continue
        if task_id not in metadata:
            continue
        when = event_timestamp(row)
        if when is None or when < cutoff:
            continue
        task_touched[task_id] = True
        next_status = _status_from_event(row)
        if not next_status:
            continue
        previous = task_status.get(task_id, '')
        if previous != 'done' and next_status == 'done':
            task_completed[task_id] = True
        if previous == 'done' and next_status in OPEN_STATUSES:
            task_reopened[task_id] = int(task_reopened.get(task_id) or 0) + 1
        task_status[task_id] = next_status
    samples: List[Dict[str, object]] = []
    for task_id in sorted(task_touched):
        task_meta = metadata.get(task_id) or {}
        completed = bool(task_completed.get(task_id))
        reopened = int(task_reopened.get(task_id) or 0)
        samples.append(
            {
                'task_id': task_id,
                'score': int(task_meta.get('score') or 0),
                'priority': int(task_meta.get('priority') or 0),
                'utility_score': float(task_meta.get('utility_score') or 0.0),
                'destructive_candidate': bool(task_meta.get('destructive_candidate', False)),
                'kernel_compaction_frontload': bool(
                    task_meta.get('kernel_compaction_frontload', False)
                ),
                'promotion_ready': bool(task_meta.get('promotion_ready', True)),
                'completed': completed,
                'reopened': reopened,
                'outcome_score': _outcome_score(completed=completed, reopened=reopened),
            }
        )
    return samples


def _collect_opportunity_pool(
    *,
    root: Path,
    latest_path: Path,
    history_glob: str,
    window_days: int,
) -> List[Dict[str, object]]:
    """Collect opportunity pool samples from latest and historical reports."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    paths: List[Path] = []
    if latest_path.exists():
        paths.append(latest_path)
    paths.extend(sorted(root.glob(history_glob)))
    pool: List[Dict[str, object]] = []
    for path in paths:
        payload = load_artifact_mapping(path)
        generated_at = _parse_ts(str(payload.get('generated_at') or ''))
        if generated_at is not None and generated_at < cutoff:
            continue
        rows = payload.get('opportunities')
        if not isinstance(rows, list):
            continue
        for item in rows:
            if not isinstance(item, dict):
                continue
            metadata_snapshot = opportunity_scoring.opportunity_task_kernel_metadata_snapshot(item)
            kernel_compaction = bool(metadata_snapshot.get('kernel_compaction_frontload', False))
            pool.append(
                {
                    'score': int(item.get('score') or 0),
                    'priority': _effective_priority(
                        item,
                        kernel_compaction=kernel_compaction,
                    ),
                    'utility_score': float(item.get('utility_score') or item.get('score') or 0.0),
                    'destructive_candidate': bool(item.get('destructive_candidate', False)),
                    'kernel_compaction_frontload': kernel_compaction,
                    'promotion_ready': bool(item.get('promotion_ready', True)),
                }
            )
    return pool


def _tune_thresholds(
    *,
    outcome_samples: List[Dict[str, object]],
    opportunity_pool: List[Dict[str, object]],
    baseline: Dict[str, object],
    target_success: float,
    target_volume: float,
    min_samples: int,
) -> Tuple[Dict[str, object], Dict[str, object]]:
    """Tune threshold values from outcome and pool metrics."""
    candidate = _normalize_thresholds(baseline)
    tuning_metrics = {
        'outcome_samples': len(outcome_samples),
        'pool_samples': len(opportunity_pool),
        'kernel_compaction_outcome_samples': sum(
            1 for item in outcome_samples if bool(item.get('kernel_compaction_frontload', False))
        ),
        'kernel_compaction_pool_samples': sum(
            1 for item in opportunity_pool if bool(item.get('kernel_compaction_frontload', False))
        ),
        'mean_outcome_score': round(_mean_outcome_score(outcome_samples), 4),
        'baseline_selected_ratio': round(_selected_ratio(opportunity_pool, baseline), 4),
    }
    if len(outcome_samples) < min_samples or not opportunity_pool:
        return candidate, tuning_metrics
    mean_outcome_score = float(tuning_metrics['mean_outcome_score'])
    selected_ratio = float(tuning_metrics['baseline_selected_ratio'])
    destructive_reopen_rate = _destructive_reopen_rate(outcome_samples)
    if mean_outcome_score < target_success:
        candidate['score_threshold'] = int(candidate.get('score_threshold') or 0) + 1
        candidate['reactivate_threshold'] = int(candidate.get('reactivate_threshold') or 0) + 1
        candidate['min_priority'] = min(5, int(candidate.get('min_priority') or 1) + 1)
        candidate['min_utility_score'] = float(candidate.get('min_utility_score') or 0.0) + 2.0
        candidate['max_actions'] = max(1, int(candidate.get('max_actions') or 1) - 1)
        candidate['apply_mode'] = 'canary'
        candidate['canary_create_limit'] = 1
        candidate['destructive_create_limit'] = 1
    elif mean_outcome_score >= min(0.98, target_success + 0.08) and selected_ratio < target_volume:
        candidate['score_threshold'] = max(8, int(candidate.get('score_threshold') or 0) - 1)
        candidate['reactivate_threshold'] = max(
            int(candidate.get('score_threshold') or 0) + 4,
            int(candidate.get('reactivate_threshold') or 0) - 1,
        )
        candidate['min_priority'] = max(1, int(candidate.get('min_priority') or 1) - 1)
        candidate['min_utility_score'] = max(
            0.0,
            float(candidate.get('min_utility_score') or 0.0) - 2.0,
        )
        candidate['max_actions'] = min(8, int(candidate.get('max_actions') or 1) + 1)
        if destructive_reopen_rate <= 0.05:
            candidate['apply_mode'] = 'full'
            candidate['canary_create_limit'] = min(
                int(candidate.get('max_actions') or 1),
                max(1, int(candidate.get('canary_create_limit') or 1) + 1),
            )
    if destructive_reopen_rate > 0.10:
        candidate['apply_mode'] = 'canary'
        candidate['destructive_create_limit'] = 1
    candidate = _normalize_thresholds(candidate)
    tuning_metrics['destructive_reopen_rate'] = round(destructive_reopen_rate, 4)
    tuning_metrics['candidate_selected_ratio'] = round(
        _selected_ratio(opportunity_pool, candidate), 4
    )
    return candidate, tuning_metrics


def _load_previous_thresholds(path: Path) -> Tuple[Dict[str, object], bool]:
    """Load previous thresholds from output JSON when present."""
    payload = load_artifact_mapping(path)
    if not payload:
        return _normalize_thresholds(DEFAULT_THRESHOLDS), False
    candidate = (
        payload.get('thresholds') if isinstance(payload.get('thresholds'), dict) else payload
    )
    if not isinstance(candidate, dict):
        return _normalize_thresholds(DEFAULT_THRESHOLDS), False
    return _normalize_thresholds(candidate), True


def _normalize_thresholds(candidate: Dict[str, object]) -> Dict[str, object]:
    """Normalize threshold payload into canonical bounds."""
    thresholds = dict(DEFAULT_THRESHOLDS)
    thresholds['score_threshold'] = max(
        8, min(60, _safe_int(candidate.get('score_threshold')) or 24)
    )
    thresholds['reactivate_threshold'] = max(
        int(thresholds['score_threshold']) + 4,
        min(70, _safe_int(candidate.get('reactivate_threshold')) or 36),
    )
    thresholds['max_actions'] = max(1, min(8, _safe_int(candidate.get('max_actions')) or 4))
    thresholds['min_priority'] = max(1, min(5, _safe_int(candidate.get('min_priority')) or 2))
    thresholds['min_utility_score'] = round(
        max(0.0, min(80.0, _safe_float(candidate.get('min_utility_score')) or 18.0)),
        4,
    )
    apply_mode = str(candidate.get('apply_mode') or thresholds['apply_mode']).strip().lower()
    thresholds['apply_mode'] = (
        apply_mode if apply_mode in APPLY_MODES else str(DEFAULT_THRESHOLDS['apply_mode'])
    )
    thresholds['canary_create_limit'] = max(
        1,
        min(
            int(thresholds['max_actions']),
            _safe_int(candidate.get('canary_create_limit')) or 1,
        ),
    )
    thresholds['destructive_create_limit'] = max(
        1,
        min(
            int(thresholds['max_actions']),
            _safe_int(candidate.get('destructive_create_limit')) or 1,
        ),
    )
    return thresholds


def _apply_drift_guard(  # noqa: PLR0913
    *,
    thresholds: Dict[str, object],
    previous: Dict[str, object],
    max_score_delta: int,
    max_reactivate_delta: int,
    max_actions_delta: int,
    max_priority_delta: int,
    max_utility_delta: float,
) -> Tuple[Dict[str, object], List[Dict[str, object]]]:
    """Clamp threshold drift compared with previous output."""
    candidate = _normalize_thresholds(thresholds)
    baseline = _normalize_thresholds(previous)
    guarded = dict(candidate)
    drift_adjustments: List[Dict[str, object]] = []
    int_fields = (
        ('score_threshold', max_score_delta),
        ('reactivate_threshold', max_reactivate_delta),
        ('max_actions', max_actions_delta),
        ('min_priority', max_priority_delta),
        ('canary_create_limit', max_actions_delta),
        ('destructive_create_limit', max_actions_delta),
    )
    for field, max_delta in int_fields:
        previous_value = int(baseline.get(field) or 0)
        candidate_value = int(candidate.get(field) or 0)
        applied = max(previous_value - max_delta, min(previous_value + max_delta, candidate_value))
        guarded[field] = applied
        if applied != candidate_value:
            drift_adjustments.append(
                {
                    'field': field,
                    'before': candidate_value,
                    'after': applied,
                    'baseline': previous_value,
                }
            )
    previous_utility = float(baseline.get('min_utility_score') or 0.0)
    candidate_utility = float(candidate.get('min_utility_score') or 0.0)
    applied_utility = max(
        previous_utility - max_utility_delta,
        min(previous_utility + max_utility_delta, candidate_utility),
    )
    guarded['min_utility_score'] = round(applied_utility, 4)
    if abs(applied_utility - candidate_utility) >= 1e-9:
        drift_adjustments.append(
            {
                'field': 'min_utility_score',
                'before': round(candidate_utility, 4),
                'after': round(applied_utility, 4),
                'baseline': round(previous_utility, 4),
            }
        )
    return _normalize_thresholds(guarded), drift_adjustments


def _selected_ratio(pool: List[Dict[str, object]], thresholds: Dict[str, object]) -> float:
    """Estimate selected/pool ratio under a threshold policy."""
    if not pool:
        return 0.0
    selected = 0
    score_threshold = int(thresholds.get('score_threshold') or 0)
    min_priority = int(thresholds.get('min_priority') or 0)
    min_utility_score = float(thresholds.get('min_utility_score') or 0.0)
    for item in pool:
        kernel_compaction = bool(item.get('kernel_compaction_frontload', False))
        effective_score_threshold = (
            min(score_threshold, 16) if kernel_compaction else score_threshold
        )
        effective_min_utility_score = (
            min(min_utility_score, 16.0) if kernel_compaction else min_utility_score
        )
        if int(item.get('score') or 0) < effective_score_threshold:
            continue
        if int(item.get('priority') or 0) < min_priority:
            continue
        if float(item.get('utility_score') or 0.0) < effective_min_utility_score:
            continue
        if not bool(item.get('promotion_ready', True)):
            continue
        selected += 1
    return float(selected) / float(len(pool))


def _mean_outcome_score(samples: List[Dict[str, object]]) -> float:
    """Return mean outcome score across samples."""
    if not samples:
        return 0.0
    return sum(float(item.get('outcome_score') or 0.0) for item in samples) / float(len(samples))


def _destructive_reopen_rate(samples: List[Dict[str, object]]) -> float:
    """Return reopen rate for destructive refactor samples."""
    destructive = [item for item in samples if bool(item.get('destructive_candidate', False))]
    if not destructive:
        return 0.0
    completed = sum(int(bool(item.get('completed'))) for item in destructive)
    reopened = sum(int(item.get('reopened') or 0) for item in destructive)
    return float(reopened) / float(max(completed, 1))


def _outcome_score(*, completed: bool, reopened: int) -> float:
    """Return one normalized outcome score for a task sample."""
    if completed and reopened == 0:
        return 1.0
    if completed:
        return 0.6
    return 0.2


def _effective_priority(item: Dict[str, object], *, kernel_compaction: bool) -> int:
    """Resolve priority using the same compaction-aware rule as task sync."""
    derived = opportunity_scoring._priority_from_score(
        score=int(item.get('score') or 0),
        destructive=bool(item.get('destructive_candidate', False)),
        kernel_compaction=kernel_compaction,
    )
    explicit = int(item.get('priority') or 0)
    if explicit <= 0:
        return derived
    if kernel_compaction:
        return max(explicit, derived)
    return explicit


def _task_id_for_opportunity(opportunity: Dict[str, object]) -> str:
    """Build deterministic task id for a refactor opportunity."""
    explicit = str(opportunity.get('id') or '').strip()
    if explicit:
        return 'refactor-{0}'.format(explicit)
    key = str(opportunity.get('key') or opportunity.get('path') or opportunity.get('domain') or '')
    return 'refactor-{0}'.format(_sha1(key)[:12])


def _status_from_event(row: Dict[str, object]) -> str:
    """Extract normalized status transition from event row."""
    return event_status(row)


def _safe_float(raw: object) -> Optional[float]:
    """Parse float safely."""
    return parse_float(raw)


def _safe_int(raw: object) -> Optional[int]:
    """Parse int safely."""
    return parse_int(raw)


def _parse_ts(value: str) -> Optional[datetime]:
    """Parse UTC timestamp value."""
    return parse_utc_timestamp(value)


def _epoch() -> datetime:
    """Return stable fallback timestamp for ordering."""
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
