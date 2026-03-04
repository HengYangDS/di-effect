"""Tune skill opportunity sync thresholds from historical outcomes."""

# ============================================================================
# Imports
# ============================================================================

import json
import re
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
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

WINDOW_DAYS_DEFAULT = 56
PROFILE_DEFAULT = 'unattended'
EVENTS_PATH_DEFAULT = 'var/tools/agents/events.log'
OPPORTUNITIES_JSON_DEFAULT = 'var/artifacts/skills/opportunities.json'
OPPORTUNITIES_HISTORY_GLOB_DEFAULT = 'var/artifacts/skills/history/opportunities_*.json'
OUTPUT_JSON_DEFAULT = 'var/artifacts/skills/opportunity_sync_policy.json'

DEFAULT_THRESHOLDS = {
    'min_priority_score': 20,
    'min_confidence': 0.45,
    'min_expected_roi': 0.25,
}

PROFILE_PRESETS: Dict[str, Dict[str, object]] = {
    'interactive': {
        'target_success': 0.60,
        'target_volume': 0.45,
        'min_samples': 8,
        'max_priority_delta': 4,
        'max_confidence_delta': 0.10,
        'max_roi_delta': 0.10,
    },
    'supervised': {
        'target_success': 0.66,
        'target_volume': 0.32,
        'min_samples': 12,
        'max_priority_delta': 3,
        'max_confidence_delta': 0.07,
        'max_roi_delta': 0.07,
    },
    'unattended': {
        'target_success': 0.72,
        'target_volume': 0.22,
        'min_samples': 16,
        'max_priority_delta': 2,
        'max_confidence_delta': 0.05,
        'max_roi_delta': 0.05,
    },
}

TASK_PREFIX = 'skill-opp-'
OPEN_STATUSES = {'now', 'next', 'blocked'}

PRIORITY_RE = re.compile(r'priority=([0-9]{1,3})')
CONFIDENCE_RE = re.compile(r'confidence=([0-9]*\.?[0-9]+)')
ROI_RE = re.compile(r'roi=([0-9]*\.?[0-9]+)')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Tune sync thresholds for skill opportunity task automation.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    events_path: str = typer.Option(
        EVENTS_PATH_DEFAULT,
        '--events-path',
        help='DECP-2 events log path (JSONL).',
    ),
    opportunities_json: str = typer.Option(
        OPPORTUNITIES_JSON_DEFAULT,
        '--opportunities-json',
        help='Latest opportunities report JSON.',
    ),
    opportunities_history_glob: str = typer.Option(
        OPPORTUNITIES_HISTORY_GLOB_DEFAULT,
        '--opportunities-history-glob',
        help='Glob pattern for historical opportunities snapshots.',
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
        help='Tuning profile: interactive, supervised, unattended.',
    ),
    target_success: Optional[float] = typer.Option(
        None,
        '--target-success',
        help='Target selected-outcome success score (0-1).',
    ),
    target_volume: Optional[float] = typer.Option(
        None,
        '--target-volume',
        help='Target projected selection volume ratio (0-1).',
    ),
    min_samples: Optional[int] = typer.Option(
        None,
        '--min-samples',
        help='Minimum number of outcome samples required for tuning.',
    ),
    max_priority_delta: Optional[int] = typer.Option(
        None,
        '--max-priority-delta',
        help='Maximum per-run change for min-priority-score.',
    ),
    max_confidence_delta: Optional[float] = typer.Option(
        None,
        '--max-confidence-delta',
        help='Maximum per-run change for min-confidence.',
    ),
    max_roi_delta: Optional[float] = typer.Option(
        None,
        '--max-roi-delta',
        help='Maximum per-run change for min-expected-roi.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run threshold tuning and write policy output."""
    args = SimpleNamespace(
        events_path=events_path,
        opportunities_json=opportunities_json,
        opportunities_history_glob=opportunities_history_glob,
        output_json=output_json,
        window_days=window_days,
        profile=profile,
        target_success=target_success,
        target_volume=target_volume,
        min_samples=min_samples,
        max_priority_delta=max_priority_delta,
        max_confidence_delta=max_confidence_delta,
        max_roi_delta=max_roi_delta,
    )
    apply_cli_options(
        ctx,
        args,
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
    """Execute tuning and write sync policy."""
    root = repo_root()
    events_path = root / args.events_path
    opportunities_json_path = root / args.opportunities_json
    output_path = root / args.output_json

    rows = _load_jsonl(events_path)
    outcome_samples = _collect_outcome_samples(rows=rows, window_days=args.window_days)
    opportunity_pool = _collect_opportunity_pool(
        root=root,
        latest_path=opportunities_json_path,
        history_glob=args.opportunities_history_glob,
        window_days=args.window_days,
    )
    candidate, tuning_metrics = _tune_thresholds(
        outcome_samples=outcome_samples,
        opportunity_pool=opportunity_pool,
        target_success=args.target_success,
        target_volume=args.target_volume,
        min_samples=args.min_samples,
    )
    previous, has_previous = _load_previous_thresholds(output_path)
    drift_guard_adjustments: List[Dict[str, object]] = []
    thresholds = candidate
    if has_previous:
        thresholds, drift_guard_adjustments = _apply_drift_guard(
            thresholds=candidate,
            previous=previous,
            max_priority_delta=args.max_priority_delta,
            max_confidence_delta=args.max_confidence_delta,
            max_roi_delta=args.max_roi_delta,
        )
    adjustments = _diff_thresholds(
        previous if has_previous else DEFAULT_THRESHOLDS,
        thresholds,
        source='previous' if has_previous else 'baseline',
    )
    payload = {
        'generated_at': _utc_now(),
        'window_days': args.window_days,
        'profile': args.profile,
        'target_success': args.target_success,
        'target_volume': args.target_volume,
        'min_samples': args.min_samples,
        'max_priority_delta': args.max_priority_delta,
        'max_confidence_delta': args.max_confidence_delta,
        'max_roi_delta': args.max_roi_delta,
        'inputs': {
            'events_path': str(events_path),
            'opportunities_json': str(opportunities_json_path),
            'opportunities_history_glob': args.opportunities_history_glob,
        },
        'sample_metrics': {
            'outcome_samples': len(outcome_samples),
            'opportunity_pool_samples': len(opportunity_pool),
        },
        'baseline_thresholds': dict(DEFAULT_THRESHOLDS),
        'previous_thresholds': previous if has_previous else None,
        'thresholds_candidate': candidate,
        'thresholds': thresholds,
        'tuning_metrics': tuning_metrics,
        'adjustments': adjustments,
        'drift_guard_adjustments': drift_guard_adjustments,
    }
    _write_json(output_path, payload)
    _write_history(output_path, payload)
    emit_line(
        'Skill sync policy tuned: profile={0}, outcomes={1}, pool={2}, output={3}'.format(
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
    max_priority_delta = (
        int(args.max_priority_delta)
        if args.max_priority_delta is not None
        else int(defaults['max_priority_delta'])
    )
    max_confidence_delta = (
        float(args.max_confidence_delta)
        if args.max_confidence_delta is not None
        else float(defaults['max_confidence_delta'])
    )
    max_roi_delta = (
        float(args.max_roi_delta)
        if args.max_roi_delta is not None
        else float(defaults['max_roi_delta'])
    )
    if target_success <= 0.0 or target_success > 1.0:
        raise typer.BadParameter('target-success must be between 0 and 1')
    if target_volume <= 0.0 or target_volume > 1.0:
        raise typer.BadParameter('target-volume must be between 0 and 1')
    if min_samples < 1:
        raise typer.BadParameter('min-samples must be >= 1')
    if max_priority_delta < 0:
        raise typer.BadParameter('max-priority-delta must be >= 0')
    if max_confidence_delta < 0.0 or max_confidence_delta > 0.40:
        raise typer.BadParameter('max-confidence-delta must be between 0 and 0.40')
    if max_roi_delta < 0.0 or max_roi_delta > 0.40:
        raise typer.BadParameter('max-roi-delta must be between 0 and 0.40')
    return SimpleNamespace(
        events_path=args.events_path,
        opportunities_json=args.opportunities_json,
        opportunities_history_glob=args.opportunities_history_glob,
        output_json=args.output_json,
        window_days=args.window_days,
        profile=str(args.profile),
        target_success=target_success,
        target_volume=target_volume,
        min_samples=min_samples,
        max_priority_delta=max_priority_delta,
        max_confidence_delta=max_confidence_delta,
        max_roi_delta=max_roi_delta,
    )


def _profile_defaults(profile: str) -> Dict[str, object]:
    """Return profile defaults for sync policy tuning."""
    if profile not in PROFILE_PRESETS:
        raise typer.BadParameter('profile must be interactive, supervised, or unattended')
    return PROFILE_PRESETS[profile]


def _collect_outcome_samples(
    *,
    rows: Iterable[Dict[str, object]],
    window_days: int,
) -> List[Dict[str, object]]:
    """Collect threshold features and outcomes from DECP-2 events."""
    ordered = sorted(
        [row for row in rows if isinstance(row, dict)],
        key=lambda row: (
            _parse_ts(str(row.get('ts') or '')) or datetime.min.replace(tzinfo=timezone.utc)
        ),
    )
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    task_features: Dict[str, Dict[str, float]] = {}
    task_status: Dict[str, str] = {}
    task_completed: Dict[str, bool] = {}
    task_reopened: Dict[str, int] = {}

    for row in ordered:
        task_id = str(row.get('task_id') or '')
        if not task_id.startswith(TASK_PREFIX):
            continue
        when = _parse_ts(str(row.get('ts') or ''))
        if when is None or when < cutoff:
            continue
        features = _extract_features(row)
        if features:
            task_features[task_id] = features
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
    for task_id, features in task_features.items():
        completed = bool(task_completed.get(task_id))
        reopened = int(task_reopened.get(task_id) or 0)
        samples.append(
            {
                'task_id': task_id,
                'priority_score': int(features['priority_score']),
                'confidence': round(float(features['confidence']), 4),
                'expected_roi': round(float(features['expected_roi']), 4),
                'completed': completed,
                'reopened': reopened,
                'outcome_score': _outcome_score(completed=completed, reopened=reopened),
            }
        )
    return samples


def _extract_features(row: Dict[str, object]) -> Optional[Dict[str, float]]:
    """Extract priority/confidence/roi features from event row."""
    payload = row.get('payload')
    payload_dict = payload if isinstance(payload, dict) else {}

    priority = _safe_int(row.get('priority_score'))
    if priority is None:
        priority = _safe_int(payload_dict.get('priority_score'))
    confidence = _safe_float(row.get('confidence'))
    if confidence is None:
        confidence = _safe_float(payload_dict.get('confidence'))
    expected_roi = _safe_float(row.get('expected_roi'))
    if expected_roi is None:
        expected_roi = _safe_float(payload_dict.get('expected_roi'))
    if priority is None or confidence is None or expected_roi is None:
        goal_text = ' '.join(
            [
                str(row.get('goal') or ''),
                str(payload_dict.get('goal') or ''),
            ]
        )
        extracted = _extract_features_from_goal(goal_text)
        if extracted:
            if priority is None:
                priority = extracted['priority_score']
            if confidence is None:
                confidence = extracted['confidence']
            if expected_roi is None:
                expected_roi = extracted['expected_roi']
    if priority is None or confidence is None or expected_roi is None:
        return None
    return {
        'priority_score': int(priority),
        'confidence': float(confidence),
        'expected_roi': float(expected_roi),
    }


def _extract_features_from_goal(text: str) -> Optional[Dict[str, float]]:
    """Extract score metadata from serialized sync goal text."""
    if not text:
        return None
    priority_match = PRIORITY_RE.search(text)
    confidence_match = CONFIDENCE_RE.search(text)
    roi_match = ROI_RE.search(text)
    if not priority_match or not confidence_match or not roi_match:
        return None
    priority = _safe_int(priority_match.group(1))
    confidence = _safe_float(confidence_match.group(1))
    expected_roi = _safe_float(roi_match.group(1))
    if priority is None or confidence is None or expected_roi is None:
        return None
    return {
        'priority_score': priority,
        'confidence': confidence,
        'expected_roi': expected_roi,
    }


def _status_from_event(row: Dict[str, object]) -> str:
    """Extract normalized status transition from event."""
    event_type = str(row.get('type') or '')
    if event_type == 'claim':
        return 'now'
    status = str(row.get('status') or '').strip()
    if status:
        return status
    payload = row.get('payload')
    if isinstance(payload, dict):
        nested = str(payload.get('status') or '').strip()
        if nested:
            return nested
    return ''


def _collect_opportunity_pool(
    *,
    root: Path,
    latest_path: Path,
    history_glob: str,
    window_days: int,
) -> List[Dict[str, object]]:
    """Collect opportunity-feature pool used for projected volume estimation."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    paths: List[Path] = []
    if latest_path.exists():
        paths.append(latest_path)
    paths.extend(sorted(root.glob(history_glob)))
    pool: List[Dict[str, object]] = []
    for path in paths:
        payload = _load_json(path)
        generated = _parse_ts(str(payload.get('generated_at') or ''))
        if generated is not None and generated < cutoff:
            continue
        rows = payload.get('opportunities')
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            score = int(row.get('score') or 0)
            priority_score = int(row.get('priority_score') or score)
            confidence = _safe_float(row.get('confidence'))
            expected_roi = _safe_float(row.get('expected_roi'))
            if confidence is None:
                confidence = _fallback_confidence(score)
            if expected_roi is None:
                expected_roi = _fallback_expected_roi(score)
            pool.append(
                {
                    'priority_score': priority_score,
                    'confidence': float(confidence),
                    'expected_roi': float(expected_roi),
                }
            )
    return pool


def _tune_thresholds(
    *,
    outcome_samples: List[Dict[str, object]],
    opportunity_pool: List[Dict[str, object]],
    target_success: float,
    target_volume: float,
    min_samples: int,
) -> Tuple[Dict[str, object], Dict[str, object]]:
    """Tune thresholds with grid search over historical outcomes."""
    baseline = dict(DEFAULT_THRESHOLDS)
    if len(outcome_samples) < min_samples:
        return baseline, {
            'reason': 'insufficient_samples',
            'samples': len(outcome_samples),
            'min_samples': min_samples,
        }
    priority_grid = [10, 14, 18, 20, 22, 24, 26, 30, 34]
    confidence_grid = [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60]
    roi_grid = [0.15, 0.20, 0.25, 0.30, 0.35, 0.40]

    candidates: List[Dict[str, object]] = []
    for priority in priority_grid:
        for confidence in confidence_grid:
            for expected_roi in roi_grid:
                metrics = _evaluate_candidate(
                    thresholds={
                        'min_priority_score': priority,
                        'min_confidence': confidence,
                        'min_expected_roi': expected_roi,
                    },
                    outcome_samples=outcome_samples,
                    opportunity_pool=opportunity_pool,
                    target_success=target_success,
                    target_volume=target_volume,
                    min_samples=min_samples,
                )
                candidates.append(metrics)
    ordered = sorted(
        candidates,
        key=lambda item: (
            float(item['objective']),
            float(item['selected_success']),
            float(item['positive_recall']),
            -abs(float(item['projected_volume']) - target_volume),
            -abs(int(item['min_priority_score']) - int(baseline['min_priority_score'])),
            -abs(float(item['min_confidence']) - float(baseline['min_confidence'])),
            -abs(float(item['min_expected_roi']) - float(baseline['min_expected_roi'])),
        ),
        reverse=True,
    )
    best = ordered[0]
    thresholds = {
        'min_priority_score': int(best['min_priority_score']),
        'min_confidence': round(float(best['min_confidence']), 2),
        'min_expected_roi': round(float(best['min_expected_roi']), 2),
    }
    top_candidates = []
    for item in ordered[:5]:
        top_candidates.append(
            {
                'min_priority_score': int(item['min_priority_score']),
                'min_confidence': round(float(item['min_confidence']), 2),
                'min_expected_roi': round(float(item['min_expected_roi']), 2),
                'objective': round(float(item['objective']), 6),
                'selected_success': round(float(item['selected_success']), 4),
                'positive_recall': round(float(item['positive_recall']), 4),
                'projected_volume': round(float(item['projected_volume']), 4),
            }
        )
    return thresholds, {
        'reason': 'optimized',
        'samples': len(outcome_samples),
        'pool_samples': len(opportunity_pool),
        'target_success': target_success,
        'target_volume': target_volume,
        'selected_success': round(float(best['selected_success']), 4),
        'selected_reopen_rate': round(float(best['selected_reopen_rate']), 4),
        'positive_recall': round(float(best['positive_recall']), 4),
        'projected_volume': round(float(best['projected_volume']), 4),
        'selected_samples': int(best['selected_samples']),
        'objective': round(float(best['objective']), 6),
        'top_candidates': top_candidates,
    }


def _evaluate_candidate(  # noqa: PLR0913
    *,
    thresholds: Dict[str, object],
    outcome_samples: List[Dict[str, object]],
    opportunity_pool: List[Dict[str, object]],
    target_success: float,
    target_volume: float,
    min_samples: int,
) -> Dict[str, object]:
    """Evaluate a threshold candidate against outcomes and projected volume."""
    selected_outcomes = [row for row in outcome_samples if _passes(row, thresholds)]
    selected_count = len(selected_outcomes)
    if selected_count == 0:
        selected_success = 0.0
        selected_reopen_rate = 1.0
    else:
        selected_success = sum(float(row.get('outcome_score') or 0.0) for row in selected_outcomes)
        selected_success /= selected_count
        selected_reopen_rate = (
            sum(1.0 for row in selected_outcomes if int(row.get('reopened') or 0) > 0)
            / selected_count
        )
    positive_total = sum(
        1 for row in outcome_samples if float(row.get('outcome_score') or 0.0) >= 0.8
    )
    positive_selected = sum(
        1 for row in selected_outcomes if float(row.get('outcome_score') or 0.0) >= 0.8
    )
    positive_recall = positive_selected / max(1, positive_total)
    volume_base = opportunity_pool if opportunity_pool else outcome_samples
    projected_selected = sum(1 for row in volume_base if _passes(row, thresholds))
    projected_volume = projected_selected / max(1, len(volume_base))
    objective = selected_success * 0.55 + positive_recall * 0.25 + projected_volume * 0.20
    if selected_success < target_success:
        objective -= (target_success - selected_success) * 0.60
    if projected_volume < target_volume:
        objective -= (target_volume - projected_volume) * 0.25
    if selected_count < max(1, min_samples // 3):
        objective -= 0.10
    return {
        'min_priority_score': int(thresholds['min_priority_score']),
        'min_confidence': float(thresholds['min_confidence']),
        'min_expected_roi': float(thresholds['min_expected_roi']),
        'selected_samples': selected_count,
        'selected_success': selected_success,
        'selected_reopen_rate': selected_reopen_rate,
        'positive_recall': positive_recall,
        'projected_volume': projected_volume,
        'objective': objective,
    }


def _passes(row: Dict[str, object], thresholds: Dict[str, object]) -> bool:
    """Return True if a row passes the candidate thresholds."""
    return (
        int(row.get('priority_score') or 0) >= int(thresholds['min_priority_score'])
        and float(row.get('confidence') or 0.0) >= float(thresholds['min_confidence'])
        and float(row.get('expected_roi') or 0.0) >= float(thresholds['min_expected_roi'])
    )


def _outcome_score(*, completed: bool, reopened: int) -> float:
    """Map lifecycle outcome to a scalar score."""
    if not completed:
        return 0.0
    if reopened <= 0:
        return 1.0
    penalty = min(0.75, reopened * 0.35)
    return round(max(0.10, 1.0 - penalty), 4)


def _apply_drift_guard(  # noqa: PLR0913
    *,
    thresholds: Dict[str, object],
    previous: Dict[str, object],
    max_priority_delta: int,
    max_confidence_delta: float,
    max_roi_delta: float,
) -> Tuple[Dict[str, object], List[Dict[str, object]]]:
    """Apply drift guard so unattended runs evolve thresholds gradually."""
    adjusted = dict(thresholds)
    adjustments: List[Dict[str, object]] = []
    adjusted['min_priority_score'], priority_adj = _clamp_delta_int(
        field='min_priority_score',
        candidate=int(
            thresholds.get('min_priority_score') or DEFAULT_THRESHOLDS['min_priority_score']
        ),
        previous=int(
            previous.get('min_priority_score') or DEFAULT_THRESHOLDS['min_priority_score']
        ),
        max_delta=max_priority_delta,
    )
    if priority_adj:
        adjustments.append(priority_adj)
    adjusted['min_confidence'], confidence_adj = _clamp_delta_float(
        field='min_confidence',
        candidate=float(thresholds.get('min_confidence') or DEFAULT_THRESHOLDS['min_confidence']),
        previous=float(previous.get('min_confidence') or DEFAULT_THRESHOLDS['min_confidence']),
        max_delta=max_confidence_delta,
    )
    if confidence_adj:
        adjustments.append(confidence_adj)
    adjusted['min_expected_roi'], roi_adj = _clamp_delta_float(
        field='min_expected_roi',
        candidate=float(
            thresholds.get('min_expected_roi') or DEFAULT_THRESHOLDS['min_expected_roi']
        ),
        previous=float(previous.get('min_expected_roi') or DEFAULT_THRESHOLDS['min_expected_roi']),
        max_delta=max_roi_delta,
    )
    if roi_adj:
        adjustments.append(roi_adj)
    adjusted['min_priority_score'] = max(1, int(adjusted['min_priority_score']))
    adjusted['min_confidence'] = round(_clamp(float(adjusted['min_confidence']), 0.0, 1.0), 2)
    adjusted['min_expected_roi'] = round(_clamp(float(adjusted['min_expected_roi']), 0.0, 1.0), 2)
    return adjusted, adjustments


def _clamp_delta_int(
    *,
    field: str,
    candidate: int,
    previous: int,
    max_delta: int,
) -> Tuple[int, Optional[Dict[str, object]]]:
    """Clamp integer delta and return adjustment details when applied."""
    if max_delta <= 0:
        if candidate != previous:
            return previous, {
                'field': field,
                'previous': previous,
                'candidate': candidate,
                'applied': previous,
                'reason': 'max_delta_zero',
            }
        return candidate, None
    lower = previous - max_delta
    upper = previous + max_delta
    applied = max(lower, min(upper, candidate))
    if applied == candidate:
        return candidate, None
    return applied, {
        'field': field,
        'previous': previous,
        'candidate': candidate,
        'applied': applied,
        'reason': 'drift_guard',
    }


def _clamp_delta_float(
    *,
    field: str,
    candidate: float,
    previous: float,
    max_delta: float,
) -> Tuple[float, Optional[Dict[str, object]]]:
    """Clamp float delta and return adjustment details when applied."""
    if max_delta <= 0.0:
        if abs(candidate - previous) > 1e-9:
            return previous, {
                'field': field,
                'previous': round(previous, 4),
                'candidate': round(candidate, 4),
                'applied': round(previous, 4),
                'reason': 'max_delta_zero',
            }
        return candidate, None
    lower = previous - max_delta
    upper = previous + max_delta
    applied = max(lower, min(upper, candidate))
    if abs(applied - candidate) <= 1e-9:
        return candidate, None
    return applied, {
        'field': field,
        'previous': round(previous, 4),
        'candidate': round(candidate, 4),
        'applied': round(applied, 4),
        'reason': 'drift_guard',
    }


def _diff_thresholds(
    previous: Dict[str, object],
    current: Dict[str, object],
    *,
    source: str,
) -> List[Dict[str, object]]:
    """Build simple threshold diff records."""
    fields = ('min_priority_score', 'min_confidence', 'min_expected_roi')
    changes: List[Dict[str, object]] = []
    for field in fields:
        before = previous.get(field)
        after = current.get(field)
        if before == after:
            continue
        changes.append({'field': field, 'source': source, 'before': before, 'after': after})
    return changes


def _load_previous_thresholds(path: Path) -> Tuple[Dict[str, object], bool]:
    """Load previous threshold payload from output path."""
    payload = _load_json(path)
    if not payload:
        return dict(DEFAULT_THRESHOLDS), False
    candidate = payload.get('thresholds')
    if not isinstance(candidate, dict):
        candidate = payload
    normalized = _normalize_thresholds(candidate)
    if not normalized:
        return dict(DEFAULT_THRESHOLDS), False
    return normalized, True


def _normalize_thresholds(raw: object) -> Dict[str, object]:
    """Normalize raw threshold mapping into canonical policy fields."""
    if not isinstance(raw, dict):
        return {}
    priority = _safe_int(raw.get('min_priority_score'))
    confidence = _safe_float(raw.get('min_confidence'))
    expected_roi = _safe_float(raw.get('min_expected_roi'))
    if priority is None or confidence is None or expected_roi is None:
        return {}
    return {
        'min_priority_score': max(1, int(priority)),
        'min_confidence': round(_clamp(float(confidence), 0.0, 1.0), 2),
        'min_expected_roi': round(_clamp(float(expected_roi), 0.0, 1.0), 2),
    }


def _load_json(path: Path) -> Dict[str, object]:
    """Load JSON object safely."""
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except ValueError:
        return {}
    if isinstance(payload, dict):
        return payload
    return {}


def _load_jsonl(path: Path) -> List[Dict[str, object]]:
    """Load JSONL rows from path."""
    if not path.exists():
        return []
    rows: List[Dict[str, object]] = []
    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except ValueError:
            continue
        if isinstance(payload, dict):
            rows.append(payload)
    return rows


def _write_json(path: Path, payload: Dict[str, object]) -> None:
    """Write latest JSON payload."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )


def _write_history(path: Path, payload: Dict[str, object]) -> None:
    """Write timestamped history payload."""
    history_dir = path.parent / 'history'
    history_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    history_path = history_dir / 'opportunity_sync_policy_{0}.json'.format(stamp)
    history_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
    )


def _safe_int(raw: object) -> Optional[int]:
    """Parse integer safely."""
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def _safe_float(raw: object) -> Optional[float]:
    """Parse float safely."""
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def _fallback_confidence(score: int) -> float:
    """Fallback confidence from raw score."""
    return max(0.30, min(0.95, score / 100.0))


def _fallback_expected_roi(score: int) -> float:
    """Fallback ROI from raw score."""
    return max(0.20, min(0.90, score / 120.0))


def _parse_ts(raw: str) -> Optional[datetime]:
    """Parse UTC timestamp or return None."""
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace('Z', '+00:00')).astimezone(timezone.utc)
    except ValueError:
        return None


def _clamp(value: float, minimum: float, maximum: float) -> float:
    """Clamp numeric value into [minimum, maximum]."""
    return max(minimum, min(maximum, value))


def _utc_now() -> str:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
